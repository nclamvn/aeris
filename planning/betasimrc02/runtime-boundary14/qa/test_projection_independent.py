"""Actual projection algorithm over finite OS source-data fixtures, no actor proof.
Full original21-role config/plan validators execute; the tiny graph is fixture
DATA to attack hash dependency boundaries, not a qualified runtime graph.
"""
from pathlib import Path
from contextlib import contextmanager,ExitStack
import copy,json,os,sys,tempfile,unittest
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;BASE=HERE.parent;ROOT=BASE.parents[2]
sys.path[:0]=[str(BASE/'runtime/source'),str(ROOT)];sys.dont_write_bytecode=True
from aeris_runtime import audit_receipt as A,integrated_release as I,release_plan_h13 as P
class ProjectionIndependentQA(unittest.TestCase):
 @contextmanager
 def fixture(self):
  with tempfile.TemporaryDirectory(prefix='projection-data-',dir=HERE)as name,ExitStack()as stack:
   root=Path(name);package=root/'planning/betasimrc02/runtime-boundary14/runtime/source/aeris_runtime';assets=package/'assets';assets.mkdir(parents=True)
   for n in('integrated-release.json','release-plan-h13.json','runtime-boundary.json'):(assets/n).write_bytes((BASE/'runtime/source/aeris_runtime/assets'/n).read_bytes())
   (root/'pilot/betaintegrated01/runtime').mkdir(parents=True);(root/'pilot/betaintegrated01/runtime/ap_stage.py').write_text('#repoOSmarker\n');(root/'native/mission-runtime').mkdir(parents=True)
   config=json.loads((assets/'integrated-release.json').read_bytes());spec=root/config['profileSpec'];spec.parent.mkdir(parents=True,exist_ok=True);spec.write_bytes((ROOT/config['profileSpec']).read_bytes())
   scenario=root/'planning/betasimrc02/g3live/scenario.py';scenario.parent.mkdir(parents=True);scenario.write_bytes((ROOT/'planning/betasimrc02/g3live/scenario.py').read_bytes())
   code=package/'producer.py';code.write_text('def produce():return "original"\n');setting=assets/'policy-fixture.json';setting.write_bytes(A.canonical({'freshnessMs':250,'allFrames':True}))
   external=root/'operational-helper.mjs';external.write_text('export const source="original";\n');proof=assets/'workload-qualification.json';proof.write_bytes(A.canonical({'fixtureNotQualification':True}))
   boundary=json.loads((assets/'runtime-boundary.json').read_bytes());row=boundary['workloadQualificationRef'];row.update(status='UNPROVED',ref={'path':str(proof.relative_to(root)),'bytes':proof.stat().st_size,'sha256':A.sha(proof.read_bytes())},sourceSHA256='a'*64);(assets/'runtime-boundary.json').write_bytes(A.canonical(boundary))
   prefix=str(package.relative_to(root));pins={prefix+'/producer.py':A.sha(code.read_bytes()),prefix+'/assets/runtime-boundary.json':'b'*64,prefix+'/assets/product-input-closure.json':'c'*64,prefix+'/assets/pipeline-writer-pins.json':'d'*64,'operational-helper.mjs':A.sha(external.read_bytes()),str(proof.relative_to(root)):A.sha(proof.read_bytes())}
   graph={'pins':pins,'entrypoints':['operational-helper.mjs'],'readInputs':sorted(pins),'aliases':{}};(assets/'product-input-closure.json').write_bytes(A.canonical(graph));(assets/'pipeline-writer-pins.json').write_bytes(A.canonical({'sourceSHA256':{'aeris_runtime/assets/runtime-boundary.json':'e'*64,'aeris_runtime/producer.py':A.sha(code.read_bytes())},'ownerSites':{'guardian':1}}))
   for obj,key,value in((A,'PACKAGE_ROOT',package),(A,'ASSET',assets/'runtime-boundary.json'),(I,'ASSET',assets/'integrated-release.json'),(P,'PACKAGE_ROOT',package),(P,'_CACHE',None)):
    stack.enter_context(patch.object(obj,key,value))
   stack.enter_context(patch.dict(os.environ,{'AERIS_REPOSITORY_ROOT':str(root)}));yield root,package,scenario,external,proof
 def test_code_config_scenario_external_and_graph_structure_change_basis(self):
  with self.fixture()as(root,package,scenario,external,proof):
   original=A.workload_basis()
   for p in(package/'producer.py',package/'assets/policy-fixture.json',scenario,external):
    raw=p.read_bytes();p.write_bytes(raw+b'\n');self.assertNotEqual(A.workload_basis(),original,p.name);p.write_bytes(raw)
   graph_path=package/'assets/product-input-closure.json';raw=graph_path.read_bytes();graph=json.loads(raw)
   for field,newvalue in(('entrypoints',['different-entrypoint.mjs']),('readInputs',[]),('aliases',{'source':'other'})):
    changed=copy.deepcopy(graph);changed[field]=newvalue;graph_path.write_bytes(A.canonical(changed));self.assertNotEqual(A.workload_basis(),original,field)
   graph_path.write_bytes(raw);self.assertEqual(A.workload_basis(),original)
 def test_only_declared_selflinks_normalize_and_unproved_remains_no_authority(self):
  with self.fixture()as(root,package,scenario,external,proof):
   original=A.workload_basis();self.assertFalse(A.normal_writer_qualification()['qualified']);self.assertFalse(A.normal_writer_qualification()['actorsAuthorized'])
   boundary_path=package/'assets/runtime-boundary.json';value=json.loads(boundary_path.read_bytes());value['workloadQualificationRef']['ref'].update(sha256='f'*64,bytes=12345);value['workloadQualificationRef']['sourceSHA256']='0'*64;boundary_path.write_bytes(A.canonical(value));proof.write_bytes(b'self-result-data changed; not proof')
   graph_path=package/'assets/product-input-closure.json';graph=json.loads(graph_path.read_bytes())
   for name in graph['pins']:
    if name==str(proof.relative_to(root))or name.endswith('/assets/runtime-boundary.json')or name.endswith('/assets/product-input-closure.json')or name.endswith('/assets/pipeline-writer-pins.json'):graph['pins'][name]='0'*64
   graph_path.write_bytes(A.canonical(graph));pipeline=package/'assets/pipeline-writer-pins.json';data=json.loads(pipeline.read_bytes());data['sourceSHA256']['aeris_runtime/assets/runtime-boundary.json']='1'*64;pipeline.write_bytes(A.canonical(data))
   self.assertEqual(A.workload_basis(),original);result=A.normal_writer_qualification();self.assertFalse(result['qualified']);self.assertFalse(result['actorsAuthorized']);self.assertFalse(result['missionAcceptance'])
if __name__=='__main__':unittest.main()
