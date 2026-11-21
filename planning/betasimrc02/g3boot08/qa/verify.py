"""Independent bounded BOOT08 seal, using the original retained gate artifact.
No candidate packaging or actors. Full JSON is stored once in the existing
immutable artifact object pool; only its compact reference uses diagnostics.
"""
from pathlib import Path
from types import SimpleNamespace
import hashlib,io,json,os,shutil,stat,sys,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];STAGE=HERE.parent/'runtime/source'
sys.path[:0]=[str(HERE),str(STAGE),str(ROOT)];sys.dont_write_bytecode=True
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
from planning.betasimrc02.g3boot08 import lifecycle as L,admission,reader_contract,run_role
from aeris_runtime import candidate,product_inputs,pipeline_contract,integrated_release,inventory
def sha(raw):return hashlib.sha256(raw).hexdigest()
def enc(value):return(json.dumps(value,sort_keys=True,separators=(',',':'))+'\n').encode()
def ref(path):return{'path':str(path.relative_to(ROOT)),'bytes':path.stat().st_size,'sha256':sha(path.read_bytes())}
def need(value,name):
 if not value:raise ValueError('BOOT08_INDEPENDENT_'+name)
def main():
 import test_admin,test_bootstrap,test_inventory
 modules=[test_admin,test_bootstrap,test_inventory]
 prior_path=ROOT/'evidence/nativejournal17/candidates/objects/8ef1f9a16540345da4573dc6d386d28a76940cb47ad9e36729cd7da2dd9ecb04'
 prior_raw=prior_path.read_bytes();need(sha(prior_raw)==prior_path.name,'PRESERVED_PRESEAL_GATE_SHA');prior=json.loads(prior_raw)
 prior_summary=prior['independentVerification'];need(prior_summary['tests']==8 and prior_summary['failures']==prior_summary['errors']==0,'PRIOR_EIGHT_TEST_RESULT')
 for m in modules:need(prior_summary['testSources'][str(Path(m.__file__).relative_to(ROOT))]==sha(Path(m.__file__).read_bytes()),'UNCHANGED_TEST_SOURCE')
 tests=8
 derivation=HERE.parent/'derivation01.json';d=json.loads(derivation.read_bytes())
 actual={str(p.relative_to(STAGE)):sha(p.read_bytes())for p in STAGE.rglob('*')if p.is_file()and'__pycache__'not in p.parts}
 need(len(actual)==182 and actual==d['sourceSHA256'],'EXACT182_SOURCE')
 changed={name for name in actual if actual[name]!=prior['sourceSHA256'][name]}
 need(changed=={'aeris_runtime/assets/product-input-closure.json','aeris_runtime/assets/pipeline-writer-pins.json'},'ONLY_CORRECTION_GENERATED_ASSETS_CHANGED')
 from planning.betasimrc02.g3boot08.bootstrap.avd_gate import expected_index,expected_config
 spec_value=json.loads((HERE.parent/'fresh-emulator-spec.json').read_bytes())
 need(spec_value['prerequisites']['avdIndex']['sha256']==sha(expected_index(ROOT)),'CORRECTED_EXACT_PROFILE_INDEX_PIN')
 need(spec_value['AVDConfigSHA256']==sha(expected_config(ROOT)),'UNCHANGED_EXACT_PROFILE_CONFIG_PIN')
 base=ROOT/'evidence/nativejournal17/candidates'/d['baseCandidateSHA256'];base_manifest=json.loads((base/'candidate.json').read_bytes())
 need(base_manifest['sourceSHA256']==d['baseSourceSHA256'],'BASE_SOURCE_MAP')
 for name,h in base_manifest['sourceSHA256'].items():need(sha((base/'source'/name).read_bytes())==h,'UNCHANGED_BASE_SOURCE')
 guard_names=('metadata_budget.py','metadata_campaign.py','host_health.py','monitor.py','policy.py','android.py','candidate.py','pipeline_contract.py','sdk_shutdown05.py')
 for name in guard_names:
  need((STAGE/'aeris_runtime'/name).read_bytes()==(base/'source/aeris_runtime'/name).read_bytes(),'UNCHANGED_GUARD:'+name)
 graph=product_inputs.validate();need(graph['pins']==d['productSourceSHA256'],'EXACT_PRODUCT_GRAPH')
 contract=pipeline_contract.require_closed_contract();names=inventory.release_root_contract(deep=True)
 native=ROOT/'evidence/betaandroid01/fresh-native-build01.json';native_raw=native.read_bytes();n=json.loads(native_raw)
 need(sha(native_raw)=='6be6215e2af4c6da1211bd26c9e8f6005493094792000d6451e8f194bf2b1971','UNCHANGED_NATIVE_RECEIPT')
 spec=ROOT/reader_contract.SPEC;raw=spec.read_bytes()
 readers=reader_contract.rehearse(SimpleNamespace(repo=ROOT,manifest={'productSourceSHA256':graph['pins'],'productInputClosure':graph,'native':{'sourcePins':n['sourcePins']}},spec_path=spec,specSHA256=sha(raw),spec=json.loads(raw)))
 closed=L.closed_writers();forecast=admission.assess('fresh-install')
 need(forecast['metadataInventoryFailure']is None and forecast['metadataCapBytes']==101*2**20,'GENUINE_NUMERIC_ADMISSION')
 need(all(forecast[k]is True for k in('diskWholeAdmitted','artifactWholeAdmitted','metadataSourceInventoryAdmitted')),'WHOLE_ADMISSION_NOT_READY')
 summary={'status':'PASS_CODE_MOCK_SOURCE_ONLY_NOT_ANDROID_ACCEPTANCE','tests':tests,'failures':0,'errors':0,'testSources':{str(Path(m.__file__).relative_to(ROOT)):sha(Path(m.__file__).read_bytes())for m in modules},'verifier':ref(Path(__file__).resolve()),'derivation':ref(derivation),
  'presealCorrection':{'priorGate':ref(prior_path),'priorGateNotFinalPackagingAuthority':True,'reason':'Copied profile index SHA corrected before any candidate or actor; prior gate retained unchanged and charged','unchangedRuntimeBehaviorFiles':180,'onlyChangedRuntimeAssets':sorted(changed),'priorEightTestsReusedOnlyAfterExactBehaviorAndTestSourceSHAJoin':True,'correctedExpectedIndexSHA256':sha(expected_index(ROOT))},
  'coverage':['actual Escrow/Inventory release-root accounting and finite foreign/source refusal','case=None Workbench failure orchestration with genuine DiagnosticJob/OwnedOutput pipe capture, emergency-only IO and primary preservation','late output captured losslessly without failed-lease refund; incomplete failure cannot qualify normal close','original1776B failure and random128KiB admin capture, overflow prefix refusal and unchanged normal2KiB success bound'],
  'fixtureSeams':'Only OS child/process facts, finite test repo/source-routing and prior fixture lookups. No live Guardian.main, SDK, Android UI, AP or SITL execution.',
  'sourceFiles':182,'productPins':len(graph['pins']),'realReaders':len(readers['inputs']),'sourceContract':contract,'retainedFailureContract':names,'oldSealedRoots':len(closed['roots']),
  'actualWholeAdmission':{k:forecast[k]for k in('metadataCapBytes','currentHostMetadataBytes','futureSharedMetadataBytes','wholeMetadataWithGateReserveBytes','metadataSourceInventoryAdmitted','artifactCurrentBytes','artifactCapBytes','artifactVersionReserveBytes','artifactWholeAdmitted','diskWholeAdmitted')},
  'adminSourceSHA256':sha((HERE.parent/'run_role.py').read_bytes()),'allExistingActorGatesStillRequired':True,'actorsStarted':False,'executionAuthorized':False,'flightAcceptance':False}
 gate={'format':'aeris-boot08-independent-packaging-gate','version':1,'status':'PASS','scope':'CODE_MOCK_EXACT_SOURCE_NOT_EXECUTION_AUTHORITY','sourceSHA256':actual,'productSourceSHA256':graph['pins'],'nativeBuildReceiptSHA256':sha(native_raw),'independentVerification':summary,'allExistingRuntimeAndResourceGatesStillRequired':True,'actorsStarted':False,'executionAuthorized':False,'flightAcceptance':False}
 raw=enc(gate);artifact=ROOT/'evidence/nativejournal17/candidates';store=artifact/'objects';digest=sha(raw);target=store/digest
 need(store.is_dir()and not any(p.is_symlink()for p in[store,*store.parents]),'ORIGINAL_ARTIFACT_POOL')
 current=candidate.allocated_artifact_union(artifact);charge=0 if target.exists()else((len(raw)+4095)//4096)*4096+8192
 need(current+charge+6*2**20<=40*2**20,'ARTIFACT_PLUS_ORIGINAL_6MIB_RESERVE')
 need(shutil.disk_usage(ROOT).free-charge>=10*2**30+64*2**20,'ORIGINAL_DISK_FLOOR')
 report={'format':'aeris-boot08-independent-qa-reference','version':1,'status':summary['status'],'tests':tests,'failures':0,'errors':0,'gate':{'path':str(target.relative_to(ROOT)),'bytes':len(raw),'sha256':digest},'derivation':ref(derivation),'sourceFiles':182,'productPins':len(graph['pins']),'adminSourceSHA256':summary['adminSourceSHA256'],'originalNativeReceiptSHA256':sha(native_raw),'actualWholeAdmission':summary['actualWholeAdmission'],'scope':summary['fixtureSeams'],'presealCorrection':{'priorGateSHA256':prior_path.name,'unchangedRuntimeBehaviorFiles':180,'profileIndexSHA256CorrectedBeforeActors':True},'noNewDiagnosticQuota':True,'actorsStarted':False,'executionAuthorized':False,'flightAcceptance':False}
 report_raw=enc(report);need(len(report_raw)<=4096,'COMPACT_METADATA_REFERENCE4K')
 need(L.physical(L.ENVELOPE_ROOT)+4096+4096+245760<=2**20,'SHARED_DIAGNOSTIC_PREFIX_AND_FINAL_REPORTS')
 _,held=candidate._object(store,raw);need(held==target and held.read_bytes()==raw and not(stat.S_IMODE(held.stat().st_mode)&0o222),'IMMUTABLE_GATE_OBJECT')
 if not L.EVIDENCE.exists():
  need(L.EVIDENCE.parent==L.ENVELOPE_ROOT and not any(p.is_symlink()for p in[L.EVIDENCE,*L.EVIDENCE.parents]),'NEW_AUTHORIZED_DIAGNOSTIC_SUBDIRECTORY')
  L.EVIDENCE.mkdir();fd=os.open(L.ENVELOPE_ROOT,os.O_RDONLY|os.O_DIRECTORY)
  try:os.fsync(fd)
  finally:os.close(fd)
 published=L.write_new(L.EVIDENCE/'qa-reference01.json',report_raw)
 print(json.dumps({'status':summary['status'],'tests':tests,'gate':report['gate'],'report':published,'diagnosticAllocatedBytes':L.physical(L.ENVELOPE_ROOT),'artifactCurrentAfterGateBytes':candidate.allocated_artifact_union(artifact),'actualWholeAdmission':summary['actualWholeAdmission']}))
if __name__=='__main__':main()
