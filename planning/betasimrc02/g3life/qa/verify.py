"""Independent packaging-only seal; never SDK/Android execution authority."""
from pathlib import Path
import datetime,hashlib,io,json,os,sys,time,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
sys.path[:0]=[str(HERE),str(HERE.parent/'runtime/source'),str(ROOT)]
sys.dont_write_bytecode=True;os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
import test_qa
from planning.betasimrc02.g3life import lifecycle
def sha(raw):return hashlib.sha256(raw).hexdigest()
def encoded(v):return(json.dumps(v,sort_keys=True,separators=(',',':'))+'\n').encode()
def ref(p):return{'path':str(p.relative_to(ROOT)),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
def main():
    stream=io.StringIO();start=time.monotonic_ns()
    q=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(test_qa))
    if not q.wasSuccessful():print(stream.getvalue());raise SystemExit(1)
    dpath=HERE.parent/'derivation01.json';d=json.loads(dpath.read_bytes())
    actual={str(p.relative_to(test_qa.STAGE)):sha(p.read_bytes())for p in test_qa.STAGE.rglob('*')if p.is_file()and '__pycache__'not in p.parts and p.suffix in('.py','.json','.txt','.parm')}
    if actual!=d['sourceSHA256']or len(actual)!=182:raise ValueError('QA_SOURCE_EXACT182')
    from aeris_runtime import product_inputs,pipeline_contract
    graph=product_inputs.validate();proof=pipeline_contract.require_closed_contract()
    if graph['pins']!=d['productSourceSHA256']:raise ValueError('QA_PRODUCT_EXACT_GRAPH')
    native=ROOT/'evidence/betaandroid01/fresh-native-build01.json'
    native_sha=sha(native.read_bytes())
    if native_sha!='6be6215e2af4c6da1211bd26c9e8f6005493094792000d6451e8f194bf2b1971':raise ValueError('QA_NATIVE_EXACT_ORIGINAL')
    real_readers=test_qa.reader.rehearse(test_qa.source_owner());closed=lifecycle.closed_writers()
    report={'format':'aeris-g3life-independent-qa','version':1,'status':'PASS_CODE_MOCK_READERS_ONLY',
        'observedUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'elapsedHostNs':time.monotonic_ns()-start,
        'testCount':q.testsRun,'failures':0,'errors':0,'testOutput':stream.getvalue(),
        'testSource':ref(HERE/'test_qa.py'),'verifierSource':ref(Path(__file__).resolve()),
        'derivation':ref(dpath),'sourceCount':len(actual),'productInputCount':len(graph['pins']),
        'nativeReceipt':ref(native),'realReaderProof':real_readers,'closedDiagnosticWriters':closed,
        'criticalPositiveConsumer':'Actual source-held32command freshinstall originalstream, bootstrapauthorization, privateTAR/profile/boot replay via genuine integrated_release.genesis_anchor and fresh_contract.verify_fresh_cold_close; no fakegenesisPASS result.',
        'negativeChecks':['328.329541ms coldnoActivity success/trueActivity250ms refusal','permit/authority flags andextra terminalfields rejected','wrongreceiver/loadedsource beforeGuardianstart','botholdroots memberships/SHA andall122failedfiles preserved','oldfailedm2801 ledgerstillOPEN+escrowactive notrefunded','realremainingEscrow active/order/sourcecandidate/tamperedledger refusals','same14owner/100MiB metadata budget','newphysicalquota allfiles/nooverwrite/appendcharge/alias/hardlink/concurrentwriter refusal','boundedfailureprefix incomplete/observedcounts+SHA, primarysurvivesdiagnosticquotafailure','originalhistoryfunctions only/no old inspect orwrite_new'],
        'fixtureSeams':['guestOS fake Device produces actualboundedcommand files/receipts; genuine runner/GuardedTransport/statusreaders/TARreplay','externalcapacity/profileownership/candidateload mocked forunitbehavior, notnormalSDKacceptance','real8reader rehearsal beforefixture injection; adaptercachedresult onlyaftergenuineunpatchedattestation, finalreal8rehearsal separatelyunmocked','newrepository/candidate/metadataRoot routing forrawgenesis fixture; genuinegenesisconsumer/body/command/TAR/profilejoins','syntheticnormallyclosed escrowfixture testsalgorithm only, notactualnormalclosure; realEscrow claim/commit/read/future_preview','historycentralerror _run synthetictrace forfaultinjection; realboundedpublisher andprimaryexception handling'],
        'productionFixReview':'Focused historycapture failure preservation correction reviewed; loaded-source guard present atfinalfreeze. No oldbytes modified byQA.',
        'qualification':'NOT_ANDROID_NOT_SDK_NOT_HOST_EXECUTION_ADMISSION',
        'actorsStarted':False,'APKRebuilt':False,'newSoftwareSigned':False,'executionAuthorized':False,'flightAcceptance':False,
        'freshHistoricalChildExecution':'Parentindependentfreshcheck required beforeactualrole; QA didnot rerunfullhistoricalchecker',
        'runtimeContract':{'sourceFiles':proof['sourceFiles'],'allOtherRuntimeGatesStillRequired':True},
        'notRun':['SDKcoldboots exit0','normalfreshterminalonAndroid','nativeG1','SITL','10minuteintegration'],
        'ENDUREHistoryChanged':False,'allExistingGuardsStillRequired':True}
    out=ROOT/'evidence/betasim-g3-life/qa'
    full=lifecycle.write_new(out/'verification01.json',encoded(report))
    gate={'format':'aeris-g3life-independent-packaging-gate','version':1,'status':'PASS',
        'scope':'EXACT_SOURCE_CODE_MOCK_REAL_READERS_ONLY_NOT_ANDROID_ACCEPTANCE',
        'sourceSHA256':actual,'productSourceSHA256':graph['pins'],'nativeBuildReceiptSHA256':native_sha,
        'fullQAReport':full,'actorsStarted':False,'executionAuthorized':False,'flightAcceptance':False,
        'allExistingRuntimeAndResourceGatesStillRequired':True}
    seal=lifecycle.write_new(out/'packaging-gate01.json',encoded(gate))
    print(json.dumps({'status':'PASS_CODE_MOCK_READERS_ONLY','tests':q.testsRun,'fullReport':full,'seal':seal,'actualDiagnosticAllocatedBytes':lifecycle.physical(lifecycle.EVIDENCE),'diagnosticCapBytes':lifecycle.LIMIT}))
if __name__=='__main__':main()
