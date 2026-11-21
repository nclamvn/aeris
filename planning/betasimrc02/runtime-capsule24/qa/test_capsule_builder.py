"""Shared-schema and actual failed-publication forensics. No actor authority."""
from pathlib import Path
import ast,hashlib,importlib.util,json,sys,unittest
from dataclasses import replace
AREA=Path(__file__).resolve().parents[1];ROOT=AREA.parents[2]
sys.path[:0]=[str(AREA/'runtime/source'),str(ROOT)]
from aeris_runtime import control_publications as C
from aeris_runtime.obligation_reader import FilesystemCut,read_original

class CapsuleBuilderTests(unittest.TestCase):
 def test_exact_shared_document_canonical_roundtrip_and_typed_negatives(self):
  kw={'candidate':'a'*64,'role':'fresh-install','slot':'m4601','role_plan_sha':'b'*64};ref={'path':'/fixture/evidence/reports/host.json','bytes':123,'sha256':'c'*64}
  v=C.authorization_document(*kw.values(),ref);raw=C.canonical(v);self.assertEqual(C.validate_authorization(json.loads(raw),**kw,host_ref=ref),v)
  self.assertIsNot(v['hostQualificationRef'],ref)
  changes=[('status','ROOT_USER_RESUMED_ACTUAL_EXECUTION_HOST_QUALIFIED_ONE_FRESH_CASE'),('status','UNKNOWN'),('version',True),('userResumedActualExecution',1),('automaticRetry',0),('authorityRestorable',0),('candidateSHA256','d'*64),('role','sdk-first'),('slot','m4602'),('rolePlanSHA256','d'*64)]
  for key,value in changes:
   with self.subTest(key=key,value=value),self.assertRaises(ValueError):C.validate_authorization({**v,key:value},**kw)
  for bad in({**v,'extra':False},{k:x for k,x in v.items()if k!='slot'},{**v,'hostQualificationRef':{**ref,'bytes':True}},{**v,'hostQualificationRef':{**ref,'sha256':'X'*64}}):
   with self.assertRaises(ValueError):C.validate_authorization(bad,**kw)
  with self.assertRaises(ValueError):C.validate_authorization(v,**kw,host_ref={**ref,'sha256':'d'*64})

 def test_four_production_call_sites_use_one_contract_without_status_alias(self):
  locations={'runtime/source/aeris_runtime/control_publications.py':('observe_authority','validate_authorization'),'runtime/source/aeris_runtime/release_plan_h13.py':('require_execution','validate_authorization'),'diagnostic_pack.py':('_intent_original','validate_authorization'),'entry.py':('supervisor_publish_control','authorization_document')}
  literal='ROOT_USER_RESUMED_ACTUAL_EXECUTION_SELECTED_COLD_CHAIN_ROLE';old='ROOT_USER_RESUMED_ACTUAL_EXECUTION_HOST_QUALIFIED_ONE_FRESH_CASE';count=0
  for rel,(function,called)in locations.items():
   tree=ast.parse((AREA/rel).read_bytes());fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name==function)
   self.assertTrue(any(isinstance(n,ast.Call)and isinstance(n.func,ast.Name)and n.func.id==called for n in ast.walk(fn)),rel)
   count+=sum(isinstance(n,ast.Constant)and n.value==literal for n in ast.walk(tree));self.assertFalse(any(isinstance(n,ast.Constant)and n.value==old for n in ast.walk(tree)),rel)
  self.assertEqual(count,1)
  tree=ast.parse((AREA/'entry.py').read_bytes());fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='supervisor_publish_continuation')
  self.assertTrue(any(isinstance(n,ast.Call)and isinstance(n.func,ast.Name)and n.func.id=='supervisor_publish_control'for n in ast.walk(fn)))

 def test_preserved_actual23_capsule_reproduces_old_reader_mismatch_without_restore_authority(self):
  old=ROOT/'planning/betasimrc02/runtime-lifecycle23';path=old/'runtime/source/aeris_runtime/control_publications.py';name='aeris_runtime.capsule24_forensic_old23';spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);sys.modules[name]=module
  try:spec.loader.exec_module(module)
  finally:sys.modules.pop(name,None)
  candidate='5d4831928aa13d20351619ba470c4f9693e2da38272025b3c1965ecc2851fcdb';native=ROOT/'evidence/nativejournal17/candidates'/candidate;mf=json.loads((native/'candidate.json').read_bytes());plan=json.loads((native/'source/aeris_runtime/assets/release-plan-h13.json').read_bytes());roles=tuple((n,row['slot'])for n,row in plan['roles'].items());rawname='evidence/betarc01/reports/runtimelifecycle23-fresh-install-authorization01.json';raw=(ROOT/rawname).read_bytes();self.assertEqual(hashlib.sha256(raw).hexdigest(),'107677c46bf3b067e120ebe2adda7e4752d9e830ba95a285c485561411a60418');auth=json.loads(raw)
  c=module.Context('a'*64,candidate,mf['productSourceSHA256']['planning/betasimrc02/runtime-lifecycle23/entry.py'],mf['sourceSHA256']['aeris_runtime/assets/release-plan-h13.json'],roles,'b'*64,mf['productSourceSHA256']['planning/betasimrc02/runtime-lifecycle23/history_phase.py'],'c'*64)
  originals=[];physical=0
  for ob in module.authority_obligations(c):
   try:value=read_original(ROOT,ob.path,maximum_logical=ob.maximum,maximum_physical=ob.maximum);physical+=value.physical
   except FileNotFoundError:value=None
   originals.append((ob.path,value))
  cut=FilesystemCut(c.source,'d'*64,physical,tuple(originals),b'{}\n');rows=module.observe_authority(cut,c,root=ROOT)
  selected=[x for x in rows if x.identity.startswith('control:fresh-install:')]
  self.assertEqual(len(selected),4);self.assertTrue(all(x.status=='INVALID'and'PUBLICATION_TYPED_status'in x.reason for x in selected))
  C.validate_authorization(auth,candidate=candidate,role='fresh-install',slot='m4501',role_plan_sha=c.role_plan_sha)
  # Acceptance of forensic DATA under its own historical identity is no grant
  # to a different release; the new role-plan/source/candidate must still join.
  with self.assertRaises(ValueError):C.validate_authorization(auth,candidate='e'*64,role='fresh-install',slot='m4601',role_plan_sha='f'*64)
  self.assertEqual(hashlib.sha256((ROOT/rawname).read_bytes()).hexdigest(),'107677c46bf3b067e120ebe2adda7e4752d9e830ba95a285c485561411a60418')

if __name__=='__main__':unittest.main()
