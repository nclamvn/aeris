"""Exact authorized admin-envelope delta; preserve all previous QA objects.
Stores one retained JSON gate in the original artifact pool and one4KiB ref.
"""
from pathlib import Path
from types import SimpleNamespace
import hashlib,io,json,os,shutil,stat,sys,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];STAGE=HERE.parent/'runtime/source'
sys.path[:0]=[str(HERE),str(STAGE),str(ROOT)];sys.dont_write_bytecode=True
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
from planning.betasimrc02.g3boot08 import lifecycle as L,admission,reader_contract,run_role
from aeris_runtime import candidate,product_inputs,pipeline_contract,inventory,integrated_release
AUTH='evidence/betasim-g3-life/boot08/diagnostic1152-authorization01.json';AUTH_SHA='7f14da2e66e0d81c707f11c57f96a62af0d5ce2c11ef2d297a00c9fe9969098a'
PRIOR='e8602dc673dc104bacc9c64950b32f76f3018e3a2d53a016dea4fc465d1bd8de'
def sha(raw):return hashlib.sha256(raw).hexdigest()
def enc(v):return(json.dumps(v,sort_keys=True,separators=(',',':'))+'\n').encode()
def ref(p):return{'path':str(p.relative_to(ROOT)),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
def need(ok,name):
 if not ok:raise ValueError('DIAG1152_INDEPENDENT_'+name)
def main():
 import test_envelope
 prior_path=ROOT/'evidence/nativejournal17/candidates/objects'/PRIOR;prior_raw=prior_path.read_bytes();need(sha(prior_raw)==PRIOR,'PRIOR_GATE_SHA');prior=json.loads(prior_raw);pv=prior['independentVerification']
 for n,h in pv['testSources'].items():need(sha((ROOT/n).read_bytes())==h,'UNCHANGED_EIGHT_TEST_SOURCES')
 oldref=ROOT/'evidence/betasim-g3-life/boot08/qa-reference01.json';need(sha(oldref.read_bytes())=='ceda1d203f26c21689453fc7e4e9ad546dfe8bd14641d1f91f9132d115384a5e','PRESERVED_QA_REFERENCE01')
 auth=ROOT/AUTH;need(sha(auth.read_bytes())==AUTH_SHA,'EXACT_USER_AUTHORIZATION')
 dpath=HERE.parent/'derivation01.json';d=json.loads(dpath.read_bytes());actual={str(p.relative_to(STAGE)):sha(p.read_bytes())for p in STAGE.rglob('*')if p.is_file()and'__pycache__'not in p.parts}
 need(actual==d['sourceSHA256']and len(actual)==182,'EXACT182_SOURCE')
 changed={n for n in actual if actual[n]!=prior['sourceSHA256'][n]};need(changed=={'aeris_runtime/assets/product-input-closure.json','aeris_runtime/assets/pipeline-writer-pins.json'},'UNCHANGED180_PRODUCTION_FILES')
 oldL=(HERE.parent/'lifecycle.py').read_bytes().replace(b'LIMIT=1152*1024;BLOCK=4096',b'LIMIT=2**20;BLOCK=4096')
 need(sha(oldL)==prior['productSourceSHA256']['planning/betasimrc02/g3boot08/lifecycle.py'],'LIFECYCLE_SCALAR_DELTA_ONLY')
 oldR=(HERE.parent/'run_role.py').read_bytes().replace(b' from planning.betasimrc02.g3boot08.lifecycle import LIMIT\n',b'').replace(b"'hardEnvelopeBytes':LIMIT",b"'hardEnvelopeBytes':2**20").replace(b"'admitted':allocated+required<=LIMIT",b"'admitted':allocated+required<=2**20").replace(b"'newDiagnosticRootQuotaBytes':0,'authorizedEnvelopeIncreaseBytes':LIMIT-2**20",b"'newDiagnosticQuotaBytes':0")
 need(sha(oldR)==pv['adminSourceSHA256'],'WRAPPER_FORECAST_DELTA_ONLY')
 annotation="runtimeSafetyGuardsUnchanged=True,authorizedDiagnosticEnvelopeAmendment={'oldBytes':2**20,'newBytes':lifecycle.LIMIT,'authorizationRef':{'path':'"+AUTH+"','sha256':'"+AUTH_SHA+"'}}"
 oldA=(HERE.parent/'admission.py').read_bytes().replace(annotation.encode(),b'guardsChanged=False')
 need(sha(oldA)==prior['productSourceSHA256']['planning/betasimrc02/g3boot08/admission.py'],'ADMISSION_PROVENANCE_FIELDS_ONLY')
 stream=io.StringIO();result=unittest.TextTestRunner(stream=stream,verbosity=1).run(unittest.defaultTestLoader.loadTestsFromModule(test_envelope))
 if not result.wasSuccessful():print(stream.getvalue());raise SystemExit(1)
 graph=product_inputs.validate();need(graph['pins']==d['productSourceSHA256']and graph['pins'].get(AUTH)==AUTH_SHA,'POSITIVE_AUTH_SOURCE_BINDING')
 contract=pipeline_contract.require_closed_contract();roots=inventory.release_root_contract(deep=True);closed=L.closed_writers()
 native=ROOT/'evidence/betaandroid01/fresh-native-build01.json';native_raw=native.read_bytes();n=json.loads(native_raw);need(sha(native_raw)==prior['nativeBuildReceiptSHA256'],'UNCHANGED_NATIVE_RECEIPT')
 spec=ROOT/reader_contract.SPEC;raw=spec.read_bytes();readers=reader_contract.rehearse(SimpleNamespace(repo=ROOT,manifest={'productSourceSHA256':graph['pins'],'productInputClosure':graph,'native':{'sourcePins':n['sourcePins']}},spec_path=spec,specSHA256=sha(raw),spec=json.loads(raw)))
 forecast=admission.assess('fresh-install');need(forecast['metadataInventoryFailure']is None and forecast['metadataCapBytes']==101*2**20,'GENUINE_METADATA_MEASUREMENT')
 need(all(forecast[k]is True for k in('diskWholeAdmitted','artifactWholeAdmitted','metadataSourceInventoryAdmitted')),'WHOLE_ADMISSION_REFUSED')
 whole={k:forecast[k]for k in('metadataCapBytes','currentHostMetadataBytes','futureSharedMetadataBytes','wholeMetadataWithGateReserveBytes','metadataSourceInventoryAdmitted','artifactCurrentBytes','artifactCapBytes','artifactVersionReserveBytes','artifactWholeAdmitted','diskWholeAdmitted')}
 order=list(integrated_release.roles());allocated=L.physical(L.ENVELOPE_ROOT);journal=run_role.JOURNAL.stat().st_size if run_role.JOURNAL.exists()else 0
 full=run_role.prefix_budget(order,order[-1],allocated=allocated+8192,journal_bytes=journal);need(full['admitted']and full['hardEnvelopeBytes']==1152*1024,'ALL21_WITH_QA_AND_PARENT4K_REFERENCES')
 summary={'status':'PASS_AUTHORIZED_ADMIN_ENVELOPE_ONLY_NOT_ANDROID_ACCEPTANCE','priorEightTestGate':ref(prior_path),'inheritedTests':8,'newTests':result.testsRun,'failures':0,'errors':0,'newTestSource':ref(Path(test_envelope.__file__)),'verifier':ref(Path(__file__).resolve()),'derivation':ref(dpath),'authorization':ref(auth),'authorizationIsUserChatNotCryptographicSignature':True,
  'strictDelta':{'unchangedRuntimeBehaviorFiles':180,'onlyChangedRuntimeAssets':sorted(changed),'lifecycle':'ONLY_LIMIT1048576_TO1179648','wrapper':'ONLY_SHARED_FORECAST_CAP_AND_EXPLICIT_INCREASE_FIELDS','admission':'ONLY_AUTHORIZED_ENVELOPE_PROVENANCE_FIELDS','newDiagnosticRootQuotaBytes':0,'authorizedEnvelopeIncreaseBytes':131072},
  'originalActorCapsUnchanged':{'metadataBytes':101*2**20,'emergencyClosureBytes':2**20,'artifactBytes':40*2**20,'artifactReserveBytes':6*2**20,'hostHealthMs':100,'writerMs':200,'freshnessMs':250,'rawBytes':131072,'failureContainerBytes':160*1024,'normalRoleBytes':2048},
  'realReaderInputs':len(readers['inputs']),'sourceContract':contract,'retainedFailureContract':roots,'oldSealedRoots':len(closed['roots']),'actualWholeAdmission':whole,'all21DiagnosticSnapshotIncludingTwoFinalReferences':full,
  'scope':'Three real budget/publisher fixture tests, unchanged original eight test sources/180 runtime bodies, real current source/readers/admission. No live Guardian/Android/SDK/AP/SITL or10minute qualification.',
  'actorsStarted':False,'executionAuthorized':False,'flightAcceptance':False}
 gate={'format':'aeris-boot08-diagnostic1152-independent-packaging-gate','version':1,'status':'PASS','scope':'EXACT_SOURCE_ADMIN_AMENDMENT_MOCK_ONLY_NOT_EXECUTION_AUTHORITY','sourceSHA256':actual,'productSourceSHA256':graph['pins'],'nativeBuildReceiptSHA256':sha(native_raw),'independentVerification':summary,'allExistingRuntimeAndResourceGatesStillRequired':True,'actorsStarted':False,'executionAuthorized':False,'flightAcceptance':False}
 raw=enc(gate);artifact=ROOT/'evidence/nativejournal17/candidates';store=artifact/'objects';digest=sha(raw);target=store/digest;current=candidate.allocated_artifact_union(artifact);charge=0 if target.exists()else((len(raw)+4095)//4096)*4096+8192
 need(current+charge+6*2**20<=40*2**20,'ARTIFACT_PLUS_UNCHANGED_RESERVE');need(shutil.disk_usage(ROOT).free-charge>=10*2**30+64*2**20,'DISK_FLOOR')
 report={'format':'aeris-boot08-diagnostic1152-independent-reference','version':1,'status':summary['status'],'gate':{'path':str(target.relative_to(ROOT)),'bytes':len(raw),'sha256':digest},'priorGateSHA256':PRIOR,'authorization':ref(auth),'newTests':result.testsRun,'inheritedTests':8,'failures':0,'errors':0,'sourceFiles':182,'productPins':len(graph['pins']),'unchangedRuntimeBodies':180,'diagnosticEnvelopeBytes':L.LIMIT,'authorizedIncreaseBytes':131072,'newDiagnosticRootQuotaBytes':0,'actualWholeAdmission':whole,'all21DiagnosticProjectedBytesIncludingTwoReferences':full['projectedPhysicalBytes'],'derivation':ref(dpath),'actorsStarted':False,'executionAuthorized':False,'flightAcceptance':False}
 report_raw=enc(report);need(len(report_raw)<=4096,'COMPACT_REFERENCE4K');need(L.physical(L.ENVELOPE_ROOT)+8192<=L.LIMIT,'TWO_FINAL_REFERENCES_FIT')
 _,held=candidate._object(store,raw);need(held==target and held.read_bytes()==raw and not(stat.S_IMODE(held.stat().st_mode)&0o222),'IMMUTABLE_GATE_OBJECT');published=L.write_new(L.EVIDENCE/'qa-reference02.json',report_raw)
 print(json.dumps({'status':summary['status'],'gate':report['gate'],'report':published,'diagnosticAllocatedBytes':L.physical(L.ENVELOPE_ROOT),'actualWholeAdmission':whole,'all21DiagnosticProjectedBytesIncludingTwoReferences':full['projectedPhysicalBytes']}))
if __name__=='__main__':main()
