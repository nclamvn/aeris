"""Inherited CAPSULE24 host-fixture regression on BETA-SIM25, never native/flight authority.

The real publisher, no-replace writes, canonical readers, observer, phase
publisher and (one test) Inventory/read_cut execute unchanged. Only fixture
paths, expected identity/eligibility DATA and original producer inputs are
substituted. No observe/admit/claim result is replaced by PASS.
"""
from pathlib import Path
from contextlib import contextmanager, ExitStack
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import patch
import ast, copy, hashlib, importlib, json, os, sys, tempfile, time, unittest

AREA=Path(__file__).resolve().parents[1];ROOT=AREA.parents[2]
sys.dont_write_bytecode=True;sys.path[:0]=[str(AREA/'runtime/source'),str(ROOT)]
E=importlib.import_module('planning.betasimrc02.runtime-betasim25.entry')
H=importlib.import_module('planning.betasimrc02.runtime-betasim25.history_phase')
from aeris_runtime import control_publications as C, metadata_campaign as M
from aeris_runtime import paths as P, inventory as I
from aeris_runtime import product_inputs, input_roles10, audit_receipt, history_storage
from aeris_runtime.metadata_budget import MetadataBudget
from aeris_runtime.integrated_release import config, roles
from aeris_runtime.obligation_reader import FilesystemCut,read_original
from aeris_runtime.resource_model import Catalogue,snapshot
from aeris_runtime.pipeline_contract import require_closed_contract

def sha(raw):return hashlib.sha256(raw).hexdigest()
def canonical(value):return C.canonical(value)

@contextmanager
def world(contract):
 with tempfile.TemporaryDirectory(prefix='capsule-independent-',dir=AREA/'qa')as name,ExitStack()as stack:
  root=Path(name);reports=root/'evidence/betarc01/reports';reports.mkdir(parents=True)
  stack.enter_context(patch.object(E,'ROOT',root))
  stack.enter_context(patch.object(H,'ROOT',root))
  stack.enter_context(patch.object(H,'_ACTIVE',None))
  stack.enter_context(patch.object(H,'_OWNER_PID',None))
  role='fresh-install';candidate='a'*64;planned=roles()[role]
  args=SimpleNamespace(candidate=candidate,role=role,through='corridor',node=None,image=None,storage_anchor=None,storage_anchor_sha=None,accepted_short=None,accepted_short_sha=None,old_fault=None,old_fault_sha=None,gate_proof=[],approved_source=[],inspect_prefix_budget=False)
  ctx=C.Context(MetadataBudget.source_identity(None),candidate,sha(Path(E.__file__).read_bytes()),sha((P.PACKAGE_ROOT/'assets/release-plan-h13.json').read_bytes()),tuple((n,v['slot'])for n,v in roles().items()),contract['sourcePinsSHA256'],sha(Path(H.__file__).read_bytes()),'d'*64,False,())
  w=SimpleNamespace(root=root,reports=reports,args=args,planned=planned,context=ctx,session=None)
  try:yield w
  finally:
   # addaudithook has no removal API: its exact callback is left inert.
   if w.session is not None:
    w.session.restore();w.session.audit_active=False

def publish(w):
 admission={**dict.fromkeys(('diskWholeAdmitted','artifactWholeAdmitted','metadataSourceInventoryAdmitted'),True),'actualFreeBytes':40*2**30,'requiredWholeFreeBytes':35*2**30,'currentHostMetadataBytes':0,'futureSharedMetadataBytes':0,'metadataCapBytes':101*2**20,'artifactCurrentBytes':0}
 return E.supervisor_publish_control(w.args,w.planned,contract={'scope':'BOUNDARY_DATA_NOT_ACTOR_CONTRACT'},reader={'scope':'EXPECTED_IDENTITY_DATA_NOT_READER_ACCEPTANCE'},preserved={'scope':'FIXTURE_NOT_HISTORICAL_VERIFICATION'},admission=admission,power={'AC':True,'batteryPercent':100,'scope':'OS_DATA'},q={'scope':'NOT_AN_ADMISSION_PERMIT'},source_sha=w.context.entry_sha)

def ctx(w,mask):return replace(w.context,required_masks=(mask,)+(0,)*20)
def described_cut(w,context):
 """Actual original reads described as component DATA, not Inventory proof."""
 originals=[]
 for obligation in C.authority_obligations(context):
  try:original=read_original(w.root,obligation.path,maximum_logical=obligation.maximum,maximum_physical=obligation.maximum)
  except FileNotFoundError:original=None
  originals.append((obligation.path,original))
 digest=sha(canonical({n:None if o is None else{'sha256':o.sha256,'identity':o.identity}for n,o in originals}))
 return FilesystemCut(context.source,digest,sum(o.physical for _,o in originals if o),tuple(originals),b'{}')
def observe(w,mask=0,completed=0):
 context=ctx(w,mask);cut=described_cut(w,context)
 rows=C.observe_authority(cut,context,root=w.root,completed=completed)
 return context,cut,[row for row in rows if row.identity.startswith('control:fresh-install:')],rows
def document(w,kind):return w.reports/('betasim25-fresh-install-'+kind+'01.json')

class InheritedCapsuleRegression(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.contract=require_closed_contract()
  cls.old_capsule=ROOT/'evidence/betarc01/reports/runtimelifecycle23-fresh-install-authorization01.json'
  cls.old_capsule_sha=sha(cls.old_capsule.read_bytes())
 @classmethod
 def tearDownClass(cls):
  assert sha(cls.old_capsule.read_bytes())==cls.old_capsule_sha

 def test_common_contract_exact_types_context_and_single_callgraph(self):
  with world(self.contract)as w:
   href,ref=publish(w);raw=document(w,'authorization').read_bytes();good=json.loads(raw)
   self.assertEqual(canonical(good),raw)
   self.assertEqual(C.validate_authorization(good,candidate=w.context.candidate,role=w.args.role,slot=w.planned['slot'],role_plan_sha=w.context.role_plan_sha,host_ref=href),good)
   changes={'status':'ROOT_USER_RESUMED_ACTUAL_EXECUTION_HOST_QUALIFIED_ONE_FRESH_CASE','version':True,'candidateSHA256':'b'*64,'role':'sdk-first','slot':'m0000','rolePlanSHA256':'c'*64,'userResumedActualExecution':1,'automaticRetry':0,'authorityRestorable':0}
   for key,value in changes.items():
    bad={**good,key:value}
    with self.subTest(field=key),self.assertRaises(ValueError):C.validate_authorization(bad,candidate=w.context.candidate,role=w.args.role,slot=w.planned['slot'],role_plan_sha=w.context.role_plan_sha,host_ref=href)
   for bad in({**good,'extra':'unknown'},{k:v for k,v in good.items()if k!='hostQualificationRef'},{**good,'status':'UNKNOWN'}):
    with self.assertRaises(ValueError):C.validate_authorization(bad,candidate=w.context.candidate,role=w.args.role,slot=w.planned['slot'],role_plan_sha=w.context.role_plan_sha)
   for refbad in({**href,'bytes':True},{**href,'sha256':'z'*64},{**href,'bytes':8193}):
    with self.assertRaises(ValueError):C.authorization_document(w.context.candidate,w.args.role,w.planned['slot'],w.context.role_plan_sha,refbad)
  files=(Path(E.__file__),P.PACKAGE_ROOT/'control_publications.py',P.PACKAGE_ROOT/'release_plan_h13.py',AREA/'diagnostic_pack.py')
  literal='ROOT_USER_RESUMED_ACTUAL_EXECUTION_SELECTED_COLD_CHAIN_ROLE'
  occurrences=[]
  for path in files:
   tree=ast.parse(path.read_bytes());occurrences.extend(str(path)for n in ast.walk(tree)if isinstance(n,ast.Constant)and n.value==literal)
  self.assertEqual(occurrences,[str(P.PACKAGE_ROOT/'control_publications.py')])
  tree=ast.parse(Path(E.__file__).read_bytes());fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='supervisor_publish_continuation')
  self.assertTrue(any(isinstance(n,ast.Call)and isinstance(n.func,ast.Name)and n.func.id=='supervisor_publish_control'for n in ast.walk(fn)))
  for path,name in((P.PACKAGE_ROOT/'release_plan_h13.py','require_execution'),(AREA/'diagnostic_pack.py','_intent_original'),(P.PACKAGE_ROOT/'control_publications.py','observe_authority')):
   fn=next(n for n in ast.parse(path.read_bytes()).body if isinstance(n,ast.FunctionDef)and n.name==name)
   self.assertTrue(any(isinstance(n,ast.Call)and isinstance(n.func,ast.Name)and n.func.id=='validate_authorization'for n in ast.walk(fn)),str(path))

 def test_real_publisher_materialization_masks_and_no_replace(self):
  with world(self.contract)as w:
   context,cut,rows,allrows=observe(w)
   self.assertEqual([r.status for r in rows],['UNPUBLISHED']*4)
   base=snapshot(Catalogue(context.source,context.roles,tuple(C.authority_obligations(context)),context.candidate),cut.metadata_bytes,None,allrows,inventory_cut_id=cut.identity)
   publish(w);context,cut,rows,allrows=observe(w,3)
   self.assertEqual([r.status for r in rows],['MATERIALIZED','MATERIALIZED','UNPUBLISHED','UNPUBLISHED'])
   funded=snapshot(Catalogue(context.source,context.roles,tuple(C.authority_obligations(context)),context.candidate),cut.metadata_bytes,None,allrows,inventory_cut_id=cut.identity)
   self.assertEqual(base.total,funded.total)
   self.assertEqual(observe(w,7)[2][0].status,'INVALID')
   prior={p.name:p.read_bytes()for p in w.reports.iterdir()}
   with self.assertRaises(ValueError):publish(w)
   self.assertEqual(prior,{p.name:p.read_bytes()for p in w.reports.iterdir()})
  with world(self.contract)as w:
   actual=E.supervisor_put_report
   def stop_after_host(path,value,*,kind):
    if kind=='authorization':raise OSError('FIXTURE_PUBLICATION_INTERRUPTED_BEFORE_AUTH')
    return actual(path,value,kind=kind)
   with patch.object(E,'supervisor_put_report',side_effect=stop_after_host),self.assertRaises(OSError):publish(w)
   self.assertEqual([r.status for r in observe(w,0)[2]],['MATERIALIZED','UNPUBLISHED','UNPUBLISHED','UNPUBLISHED'])
   self.assertTrue(all(r.status=='INVALID'for r in observe(w,3)[2]))

 def test_reader_rejects_wrong_capsule_host_context_and_alias(self):
  with world(self.contract)as w:
   publish(w);path=document(w,'authorization');raw=path.read_bytes();good=json.loads(raw)
   changes=[{**good,'status':'ROOT_USER_RESUMED_ACTUAL_EXECUTION_HOST_QUALIFIED_ONE_FRESH_CASE'},{**good,'status':'UNKNOWN'},{**good,'automaticRetry':0},{**good,'candidateSHA256':'f'*64},{**good,'role':'sdk-first'},{**good,'slot':'m0000'},{**good,'rolePlanSHA256':'c'*64},{**good,'extra':False}]
   for key,value in(('sha256','e'*64),('bytes',1),('path','evidence/foreign-host.json')):changes.append({**good,'hostQualificationRef':{**good['hostQualificationRef'],key:value}})
   for value in changes:
    path.write_bytes(canonical(value))
    with self.subTest(value=value):self.assertTrue(all(r.status=='INVALID'for r in observe(w,3)[2]))
   path.write_bytes(raw);host=document(w,'host');hostraw=host.read_bytes();value=json.loads(hostraw);value['adminSourceSHA256']='e'*64;host.write_bytes(canonical(value));self.assertTrue(all(r.status=='INVALID'for r in observe(w,3)[2]));host.write_bytes(hostraw)
   host.unlink();self.assertTrue(all(r.status=='INVALID'for r in observe(w,3)[2]));host.write_bytes(hostraw)
   path.unlink();path.symlink_to(host.name)
   with self.assertRaises(OSError):observe(w,3)

 def test_actual_phase_handoff_consume_and_replay_fences(self):
  with world(self.contract)as w:
   publish(w);s=H._Session(w.args.role,w.context.candidate).enter();w.session=s
   with self.assertRaises(ValueError):H.require_consumed(w.args.role,w.context.candidate)
   s.phase='AUDIT_VALIDATED';receipt={'path':'EXPECTED_IDENTITY_DATA_NOT_AUDIT_AUTHORITY','bytes':1,'sha256':'e'*64}
   s.history_ref=receipt;s.audit_binding={'candidateSHA256':w.context.candidate,'sourcePinsSHA256':w.context.source_pins,'scope':'AS_OF_AUDIT','currentSourceGatesVerified':True,'currentArchiveIntegrityClaim':False,'actorsAuthorized':False,'receiptRef':receipt}
   actual=s._publish;seen=[]
   def publish_phase(path,value):
    ref=actual(path,value)
    if path.name.endswith('handoff.json'):
     seen.append('handoff');self.assertEqual([r.status for r in observe(w,7)[2]],['MATERIALIZED']*3+['UNPUBLISHED']);self.assertTrue(all(r.status=='INVALID'for r in observe(w,15)[2]))
    return ref
   with patch.object(s,'_publish',side_effect=publish_phase):s.consume()
   self.assertEqual(seen,['handoff']);self.assertEqual(s.phase,'CONSUMED');self.assertEqual([r.status for r in observe(w,15)[2]],['MATERIALIZED']*4)
   self.assertTrue(all(r.status=='PUBLISHED'for r in observe(w,15,completed=1)[2])) # observer DATA only, not closed-owner authority
   H.require_consumed(w.args.role,w.context.candidate)
   with self.assertRaises(ValueError):s.consume()
   own=s.root_pid;s.root_pid=own+100000
   with self.assertRaises(ValueError):H.require_consumed(w.args.role,w.context.candidate)
   s.root_pid=own
   with patch.object(H,'_ACTIVE',None),self.assertRaises(ValueError):H.require_consumed(w.args.role,w.context.candidate)
   consumed=s.marker_paths()[1];original=consumed.read_bytes();bad=json.loads(original);bad['rootPID']+=1;consumed.write_bytes(canonical(bad));self.assertTrue(all(r.status=='INVALID'for r in observe(w,15)[2]))
   with self.assertRaises(ValueError):H.require_consumed(w.args.role,w.context.candidate)
   consumed.write_bytes(original)
   handoff=s.marker_paths()[0];original=handoff.read_bytes();bad=json.loads(original);bad['candidateSHA256']='f'*64;handoff.write_bytes(canonical(bad));self.assertTrue(all(r.status=='INVALID'for r in observe(w,15)[2]))
   with self.assertRaises(ValueError):H.require_consumed(w.args.role,w.context.candidate)
  self.assertIsNone(H._ACTIVE);self.assertIsNone(H._OWNER_PID)
  self.assertEqual(H._ambient(),[])

 def test_real_inventory_read_cut_after_actual_publication(self):
  with world(self.contract)as w:
   cases=w.root/'evidence/betarc01';case=cases/w.planned['slot'];case.mkdir();planning=w.root/'planning';planning.mkdir();avd=w.root/'avd';avd.mkdir()
   for name in json.loads((P.PACKAGE_ROOT/'assets/history-storage.json').read_bytes())['roots']:(cases/name).mkdir()
   baseline={'format':'aeris-runtime-avd-baseline','version':1,'path':str(avd.resolve()),'observedHostNs':time.monotonic_ns(),'allocatedBytes':0,'fileAllocations':{},'growthPolicy':'SUM_POSITIVE_PER_PATH_DEVICE_INODE_NO_CONTRACTION_OFFSET'}
   artifact=ROOT/'evidence/nativejournal17/candidates'
   with patch.dict(os.environ,{'AERIS_REPOSITORY_ROOT':str(ROOT),'AERIS_CANDIDATE_DIR':str(artifact/('a'*64)),'AERIS_CANDIDATE_SHA256':'a'*64}):
    inventory=I.Inventory(case,planning,avd,baseline,artifact_root=artifact)
    context=ctx(w,0)
    with patch.object(C,'context_from_selected',side_effect=lambda role:context),patch.object(M,'metadata_root',return_value=cases/Path(config()['metadataRoot']).name),patch.object(P,'repository',return_value=w.root):before=M.read_cut(inventory,w.args.role)
    publish(w);context=ctx(w,3)
    with patch.object(C,'context_from_selected',side_effect=lambda role:context),patch.object(M,'metadata_root',return_value=cases/Path(config()['metadataRoot']).name),patch.object(P,'repository',return_value=w.root):after=M.read_cut(inventory,w.args.role)
   selected=[x for x in after['observations']if x.identity.startswith('control:fresh-install:')]
   self.assertEqual([x.status for x in selected],['MATERIALIZED','MATERIALIZED','UNPUBLISHED','UNPUBLISHED'])
   self.assertEqual(before['futureBytes']-after['futureBytes'],8192)
   self.assertEqual(after['currentBytes']-before['currentBytes'],8192)
   self.assertEqual(after['cut'].total,before['cut'].total)
   self.assertFalse(after['sourceOnly']);self.assertFalse(after['actorsStarted']);self.assertFalse(any('PUBLICATION_TYPED_status'in x.reason for x in selected))

if __name__=='__main__':unittest.main()
