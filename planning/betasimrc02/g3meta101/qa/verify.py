"""Independent exact-source/mock packaging gate. Not host/runtime authority."""
from pathlib import Path
from types import SimpleNamespace
import datetime,hashlib,io,json,os,sys,time,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];STAGE=HERE.parent/'runtime/source'
sys.path[:0]=[str(HERE),str(STAGE),str(ROOT)];sys.dont_write_bytecode=True
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
import test_qa
from planning.betasimrc02.g3meta101 import lifecycle as L,admission,reader_contract as reader,test_budget_phase,test_callers
def sha(raw):return hashlib.sha256(raw).hexdigest()
def encoded(v):return(json.dumps(v,sort_keys=True,separators=(',',':'))+'\n').encode()
def ref(p):return{'path':str(p.relative_to(ROOT)),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
def main():
    start=time.monotonic_ns();stream=io.StringIO();loader=unittest.defaultTestLoader
    modules=[test_budget_phase,test_callers,test_qa]
    suite=unittest.TestSuite(loader.loadTestsFromModule(m)for m in modules)
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    if not result.wasSuccessful():print(stream.getvalue());raise SystemExit(1)
    derive_path=HERE.parent/'derivation01.json';d=json.loads(derive_path.read_bytes())
    auth_path=ROOT/'evidence/betasim-g3-life/meta10107/metadata101-authorization01.json'
    auth_sha=sha(auth_path.read_bytes())
    if auth_sha!='e6bd43e9559cb223636e83c03cb2ac149e52be175c05d9a37ccb6b2bc4a9ee8b'or d['metadataAuthorizationSHA256']!=auth_sha:raise ValueError('QA_EXACT_USER_METADATA_AUTHORIZATION')
    observed={str(p.relative_to(STAGE)):sha(p.read_bytes())for p in STAGE.rglob('*')if p.is_file()and '__pycache__'not in p.parts and p.suffix in('.py','.json','.txt','.parm')}
    if observed!=d['sourceSHA256']or len(observed)!=182:raise ValueError('QA_EXACT_DERIVED_SOURCE182')
    base=ROOT/'planning/betasimrc02/g3drain/runtime/source'
    base_derivation=ROOT/d['baseDerivation']
    if sha(base_derivation.read_bytes())!=d['baseDerivationSHA256']:raise ValueError('QA_OLD_DRAIN_DERIVATION_CHANGED')
    for name,h in d['baseSourceSHA256'].items():
        if sha((base/name).read_bytes())!=h:raise ValueError('QA_OLD_BASE_SOURCE_CHANGED:'+name)
    old_graph=json.loads(base_derivation.read_bytes())['productSourceSHA256']
    for name,h in old_graph.items():
        if sha((ROOT/name).read_bytes())!=h:raise ValueError('QA_OLD_DRAIN_PRODUCT_SOURCE_CHANGED:'+name)
    from aeris_runtime import product_inputs,pipeline_contract,metadata_budget as MB
    graph=product_inputs.validate();contract=pipeline_contract.require_closed_contract()
    if graph['pins']!=d['productSourceSHA256']:raise ValueError('QA_EXACT_PRODUCT_GRAPH')
    native=ROOT/'evidence/betaandroid01/fresh-native-build01.json';native_sha=sha(native.read_bytes())
    if native_sha!='6be6215e2af4c6da1211bd26c9e8f6005493094792000d6451e8f194bf2b1971':raise ValueError('QA_NATIVE_ORIGINAL_RECEIPT')
    n=json.loads(native.read_bytes());spec=ROOT/reader.SPEC;raw=spec.read_bytes()
    owner=SimpleNamespace(repo=ROOT,manifest={'productSourceSHA256':graph['pins'],'productInputClosure':graph,'native':{'sourcePins':n['sourcePins']}},spec_path=spec,specSHA256=sha(raw),spec=json.loads(raw))
    real_reader=reader.rehearse(owner);closed=L.closed_writers()
    # This must be a genuine source/inventory/closedseal assessment. A schema
    # exception or hidden inventory error is not relabeled numeric quota refusal.
    forecast=admission.assess('fresh-install')
    if forecast.get('metadataInventoryFailure')is not None or type(forecast.get('currentHostMetadataBytes'))is not int:raise ValueError('QA_ACTUAL_ADMISSION_INVENTORY_NOT_MEASURED:'+str(forecast.get('metadataInventoryFailure')))
    if forecast['metadataCapBytes']!=101*2**20 or forecast['artifactCapBytes']!=40*2**20 or forecast['artifactVersionReserveBytes']!=6*2**20:raise ValueError('QA_ORIGINAL_CAPS')
    entry_path=ROOT/'evidence/betasim-g3-life/drain06/entry01.json';entry=json.loads(entry_path.read_bytes())
    for name,h in entry['frozenLifeSourceFiles'].items():
        if sha((ROOT/name).read_bytes())!=h:raise ValueError('QA_FROZEN_LIFE_SOURCE_CHANGED:'+name)
    slots_path=ROOT/'evidence/betasim-g3-life/drain06/retained-slots01.json';slots=json.loads(slots_path.read_bytes())
    for slot,rows in slots['slots'].items():
        actual={str(p.relative_to(ROOT)):sha(p.read_bytes())for p in(ROOT/'evidence/betarc01'/slot).rglob('*')if p.is_file()}
        if actual!=rows:raise ValueError('QA_RETAINED_SLOT_MEMBERSHIP_OR_SHA:'+slot)
    report={'format':'aeris-g3meta101-independent-qa','version':1,'status':'PASS_EXACT_SOURCE_MOCK_ONLY_NOT_EXECUTION_AUTHORITY',
        'observedUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'elapsedHostNs':time.monotonic_ns()-start,
        'testCount':result.testsRun,'independentFocusedCallerTests':loader.loadTestsFromModule(test_qa).countTestCases(),
        'builderRegressionRerunTests':sum(loader.loadTestsFromModule(m).countTestCases()for m in modules[:2]),
        'failures':0,'errors':0,'testOutput':stream.getvalue(),'derivation':ref(derive_path),'nativeReceipt':ref(native),
        'testSource':ref(HERE/'test_qa.py'),'verifierSource':ref(Path(__file__).resolve()),'sourceCount':len(observed),'changedFiles':d['changedFiles'],'productInputCount':len(graph['pins']),
        'authorization':ref(auth_path),'metadataDeltaBytes':2**20,'oldMetadataCapBytes':100*2**20,'newMetadataCapBytes':101*2**20,'oldDRAINBaseDerivation':ref(base_derivation),'oldDRAINSourceFilesVerified':len(d['baseSourceSHA256']),'oldDRAINProductPinsVerified':len(old_graph),
        'realEightReaderRehearsal':real_reader,'actualClosedOldDiagnosticWriters':closed,
        'actualReadOnlyAdmission':forecast,'metadataOverCapBytes':max(0,forecast['wholeMetadataWithGateReserveBytes']-forecast['metadataCapBytes']),
        'retainedSlots':{slot:len(rows)for slot,rows in slots['slots'].items()},'normalQualifiedHistoricalSlot':'m3001_RETAINED_NOT_NEW_EXECUTION_CREDIT',
        'sourceContract':{'sourceFiles':contract['sourceFiles'],'allOtherRuntimeGatesStillRequired':True},
        'normalFunding':{'existingOwners':len(MB.OWNERS),'metadataCapBytes':MB.CAP,'emergencyClosureBytes':MB.CLOSURE,'closureOwnerSubcapBytes':MB.CLOSING_OWNERS['closure'],'normalReserveSource':MB.normal_reserve_requirements(),'normalCleanupReserveSourceBytes':MB.NORMAL_CLEANUP_GUARDIAN,'newQuotaGranted':False,'failedReserveRefunded':False},
        'executedGenuineCallerPaths':['WorkbenchRuntime.close_maintenance with realProductWriter/ResourceMonitor/OnceStore (builder regression)','WorkbenchRuntime.close_native_only with actualnativeAckclose LIVE before normalgrant, Writer/Monitor.close and originalprefixreader','WorkbenchRuntime.close_guardian with actualDiagnosticJob/OwnedOutput/finalmetrics/IPCTraceRing/HostDiskObserver.export+flush','MetadataBudget/actualEscrow21role payloadmatrix includingpreactorreserves/normal/emergency/closedcommit','WorkbenchRuntime.write->metadata_campaign.finalize before/afterglobaldurablecommit failures with unchangedclosedlocalledger','sdk_shutdown05.request_stop->actualcleanup_operation/capture_command/ensure whenregularGuardianpoolzero; oneACK andnonzeroqueryfailure','AndroidDevice.command/_command realpipe capture wait/boot/UID2000/rootexit1/readonlywait/UID0/sameboot: no rootretry, LIVE remainsuntilvalidclassification'],
        'fixtureSeams':['SDK/emulator/companion OS processes andwriterthread/socket facts are simulated; no OSflightactor','priorSDKnormal_close rawprooflookup is stubbed inrootcaller tests; request_stop itself executesgenuinecode withonlyspawnfakepipes','nativecrypto/archive/health-state lookups are synthetic, not nativeUI/flightproof','nativeMonitor auditfixture reusesboundedpriorcapture values with explicitmocknewsourcebinding; actualparser/Budget/Monitor methods execute, no newlivenessqualification','21role matrix uses actualBudget/Escrow but mockeligibilitywitnesses, not21completeSDK/native/flightmissions','postCLOSED diagnosticpublisher rerouted tofixture directory forbefore/aftercommit tests'],
        'notExecutedBranches':['actualemulator/Guardian.main lifecycle and liveHostHealth/powerhelper sampling','Android/JNI nativeUI and physicaljournal lifecycle','actualArduPilot/SITL/manual/AUTO/video/payload pipeline','G3 deep AP reboot/native restart/interruption helper integration (sourcebindingsonly inthisscope)','normal_close actualSDK/Guardian physicalverifier againstnewrealrun; callerprooflookup is synthetic','10minuteBeta integration'],
        'qualification':'CODE_MOCK_ONLY; ACTUAL_RUNTIME_REQUIRES_FRESH_ADMISSION_ALL_RETAINED_DIAGNOSTIC_BUDGETS_AND_ROLE_GATES',
        'diagnosticEnvelope':'Existing cumulative1MiB evidence/betasim-g3-life only; source/mock seal grants no additional quota or complete future role-capture budget. Contractor must prove reachable finite capture plan before actors.',
        'AndroidStarted':False,'SITLStarted':False,'APKRebuilt':False,'softwareSigned':False,'actorsStarted':False,'executionAuthorized':False,'flightAcceptance':False,'onlyMetadataCap100To101Authorized':True,'allOtherNumericGuardsUnchanged':True,'ENDUREHistoryChanged':False,
        'cleanup':'All temporary unitfixture roots/pipes/threads cleaned; no projectcopy/install/build/Docker created.'}
    full=L.write_new(L.EVIDENCE/'qa/verification01.json',encoded(report))
    gate={'format':'aeris-g3meta101-independent-packaging-gate','version':1,'status':'PASS','scope':'EXACT_SOURCE_CODE_MOCK_READERS_ONLY_NOT_HOST_RUNTIME_ADMISSION',
        'sourceSHA256':observed,'productSourceSHA256':graph['pins'],'nativeBuildReceiptSHA256':native_sha,'fullQAReport':full,
        'actorsStarted':False,'executionAuthorized':False,'flightAcceptance':False,'allExistingRuntimeAndResourceGatesStillRequired':True}
    seal=L.write_new(L.EVIDENCE/'qa/packaging-gate01.json',encoded(gate))
    print(json.dumps({'status':report['status'],'tests':result.testsRun,'independentCallerTests':report['independentFocusedCallerTests'],'report':full,'seal':seal,'actualMetadataAdmitted':forecast['metadataSourceInventoryAdmitted'],'actualMetadataProjected':forecast['wholeMetadataWithGateReserveBytes'],'actualMetadataCap':forecast['metadataCapBytes'],'diagnosticEnvelopeAllocatedBytes':L.physical(L.ENVELOPE_ROOT)}))
if __name__=='__main__':main()
