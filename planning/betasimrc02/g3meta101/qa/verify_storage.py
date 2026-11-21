"""Compact final storage delta seal. Preserve prior full source/mock proof."""
from pathlib import Path
from types import SimpleNamespace
import datetime,hashlib,io,json,os,sys,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];STAGE=HERE.parent/'runtime/source'
sys.path[:0]=[str(HERE),str(STAGE),str(ROOT)];sys.dont_write_bytecode=True
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
import test_storage
from planning.betasimrc02.g3meta101 import lifecycle as L,admission,reader_contract as reader,run_role as admin
from aeris_runtime import product_inputs,pipeline_contract,integrated_release
def sha(raw):return hashlib.sha256(raw).hexdigest()
def ref(p):return{'path':str(p.relative_to(ROOT)),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
def enc(v):return(json.dumps(v,sort_keys=True,separators=(',',':'))+'\n').encode()
def main():
    old_report=L.EVIDENCE/'qa/verification01.json';old_gate=L.EVIDENCE/'qa/packaging-gate01.json'
    if sha(old_report.read_bytes())!='2285839e17bad972ccc557012357f6e2fa66f5881a06e81f99cbeecd4e7a3780'or sha(old_gate.read_bytes())!='8fb42c76f4e0301c285e01e2504f0ef71a0f402b11d18f81077d2ff282aa069d':raise ValueError('PRIOR_QA_PROOF_CHANGED')
    previous=json.loads(old_gate.read_bytes());derive=HERE.parent/'derivation01.json';d=json.loads(derive.read_bytes())
    actual={str(p.relative_to(STAGE)):sha(p.read_bytes())for p in STAGE.rglob('*')if p.is_file()and '__pycache__'not in p.parts and p.suffix in('.py','.json','.txt','.parm')}
    if actual!=d['sourceSHA256']or len(actual)!=182:raise ValueError('FINAL_SOURCE_EXACT182')
    changed={n for n in actual if actual[n]!=previous['sourceSHA256'][n]}
    allowed={'aeris_runtime/assets/product-input-closure.json','aeris_runtime/assets/pipeline-writer-pins.json'}
    if changed!=allowed:raise ValueError('STORAGE_RUNTIME_DELTA_NOT_GENERATED_ASSETS_ONLY:'+str(changed))
    stream=io.StringIO();q=unittest.TextTestRunner(stream=stream,verbosity=1).run(unittest.defaultTestLoader.loadTestsFromModule(test_storage))
    if not q.wasSuccessful():print(stream.getvalue());raise SystemExit(1)
    graph=product_inputs.validate();contract=pipeline_contract.require_closed_contract()
    if graph['pins']!=d['productSourceSHA256']:raise ValueError('FINAL_PRODUCT_GRAPH')
    native=ROOT/'evidence/betaandroid01/fresh-native-build01.json';native_sha=sha(native.read_bytes());n=json.loads(native.read_bytes())
    if native_sha!=previous['nativeBuildReceiptSHA256']:raise ValueError('UNCHANGED_NATIVE_RECEIPT')
    p=ROOT/reader.SPEC;raw=p.read_bytes();real=reader.rehearse(SimpleNamespace(repo=ROOT,manifest={'productSourceSHA256':graph['pins'],'productInputClosure':graph,'native':{'sourcePins':n['sourcePins']}},spec_path=p,specSHA256=sha(raw),spec=json.loads(raw)))
    closed=L.closed_writers();forecast=admission.assess('fresh-install')
    if forecast.get('metadataInventoryFailure')is not None or forecast['metadataCapBytes']!=101*2**20:raise ValueError('REAL_ADMISSION_NOT_MEASURED')
    # Source-held current bytes are measured again by the contractor after final
    # gate/publication receipts. Forecast is never actor execution authority.
    journal_size=admin.JOURNAL.stat().st_size if admin.JOURNAL.exists()else 0
    order=list(integrated_release.roles());physical=L.physical(L.ENVELOPE_ROOT)
    report={'format':'aeris-meta101-storage-independent-delta-qa','version':1,'status':'PASS_STORAGE_DELTA_CODE_ONLY_NOT_EXECUTION_AUTHORITY','observedUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'prior37TestQA':ref(old_report),'priorExactSourceGate':ref(old_gate),'storageTests':q.testsRun,'failures':0,'errors':0,'testSource':ref(HERE/'test_storage.py'),'verifier':ref(Path(__file__).resolve()),'derivation':ref(derive),
        'unchangedRuntimeBehaviorBytes':180,'onlyChangedRuntimeAssets':sorted(changed),'sourceCount':182,'productPins':len(graph['pins']),'unchangedNativeReceiptSHA256':native_sha,
        'newStorageCoverage':['full prior result/stdout/stderr exact gzip/base64/length/SHA roundtrip, actorsFalse preserved','trailing gzip, stream tamper, decompression bomb and incompressible normal-size refusal','real bounded publisher/reference path/SHA/flag checks using temporary fixtures','full131072 binary/NUL raw admin record roundtrip; truncated/hash-fault refusal; seven-role prefix exactcapedge; wrongcandidate rejected beforePopen'],
        'mockScope':'Codec/reference/forecast checks only. Historical observation is prior-byte fixture, not current-candidate classification. Temporary roots removed. No actors.',
        'realSourceChecks':{'readerInputs':len(real['inputs']),'realSourcePinReadIndex':real['actualSourcePinAndReadIndex'],'oldSealedRootsVerified':len(closed['roots']),'sourceContractFiles':contract['sourceFiles']},
        'actualWholeAdmission':{k:forecast[k]for k in ('metadataCapBytes','currentHostMetadataBytes','futureSharedMetadataBytes','wholeMetadataWithGateReserveBytes','metadataSourceInventoryAdmitted','metadataInventoryFailure','artifactCapBytes','artifactVersionReserveBytes','artifactWholeAdmitted','diskWholeAdmitted')},
        'adminPrefixSnapshot':admin.prefix_budget(order,'corridor',allocated=physical,journal_bytes=journal_size),'adminAll21Snapshot':admin.prefix_budget(order,order[-1],allocated=physical,journal_bytes=journal_size),
        'allActualActorGatesStillRequired':True,'noDiagnosticQuotaAdded':True,'metadataCapOnlyAuthorized100To101':True,'actorsStarted':False,'AndroidStarted':False,'SITLStarted':False,'executionAuthorized':False,'flightAcceptance':False,
        'notExecuted':'Actual Guardian.main/live samplers/AndroidUI/G3 faults/SITL/10minute beta remain unexecuted byQA. Contractor must recalculate finite diagnostic prefix after all final receipts and satisfy original role gates.'}
    full=L.write_new(L.EVIDENCE/'qa/verification02.json',enc(report))
    gate={'format':'aeris-meta101-independent-final-packaging-gate','version':1,'status':'PASS','scope':'EXACT_SOURCE_PLUS_LOSSLESS_ADMIN_STORAGE_MOCK_ONLY_NOT_HOST_EXECUTION_AUTHORITY','sourceSHA256':actual,'productSourceSHA256':graph['pins'],'nativeBuildReceiptSHA256':native_sha,'fullQAReport':full,'priorQAReport':ref(old_report),'actorsStarted':False,'executionAuthorized':False,'flightAcceptance':False,'allExistingRuntimeAndResourceGatesStillRequired':True}
    seal=L.write_new(L.EVIDENCE/'qa/packaging-gate02.json',enc(gate))
    now=L.physical(L.ENVELOPE_ROOT)
    print(json.dumps({'status':report['status'],'storageTests':q.testsRun,'report':full,'seal':seal,'diagnosticAllocatedBytes':now,'currentPrefixAfterSeal':admin.prefix_budget(order,'corridor',allocated=now,journal_bytes=journal_size)}))
if __name__=='__main__':main()
