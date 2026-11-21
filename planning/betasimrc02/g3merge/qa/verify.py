"""Compact independent source/replay report and exact packaging-only gate."""
from pathlib import Path
import datetime,hashlib,importlib.util,io,json,os,sys,time,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
OUT=ROOT/'evidence/betasim-g3-reader/merge04/qa'
sys.path[:0]=[str(HERE),str(HERE.parent/'runtime/source'),str(ROOT)]
sys.dont_write_bytecode=True;os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
import test_qa
def sha(raw):return hashlib.sha256(raw).hexdigest()
def encoded(value):return(json.dumps(value,sort_keys=True,separators=(',',':'))+'\n').encode()
def exact(path,pins):
    observed={str(p.relative_to(path)):sha(p.read_bytes())for p in path.rglob('*')if p.is_file()and '__pycache__'not in p.parts and p.suffix in('.py','.json','.txt','.parm')}
    if observed!=pins:raise ValueError('QA_EXACT_SOURCE_MEMBER_OR_SHA')
def put(name,value):
    raw=encoded(value)
    with(OUT/name).open('xb')as f:f.write(raw)
    return{'path':str((OUT/name).relative_to(ROOT)),'bytes':len(raw),'sha256':sha(raw)}
def main():
    started=time.monotonic_ns();stream=io.StringIO()
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(test_qa))
    if not result.wasSuccessful():
        print(stream.getvalue());raise SystemExit(1)
    derive_path=HERE.parent/'derivation01.json';derive=json.loads(derive_path.read_bytes())
    exact(test_qa.STAGE,derive['sourceSHA256'])
    from aeris_runtime import product_inputs,pipeline_contract
    graph=product_inputs.validate();readers=test_qa.reader.rehearse(test_qa.owner())
    closure=pipeline_contract.require_closed_contract()
    if graph['pins']!=derive['productSourceSHA256']:raise ValueError('QA_PRODUCT_PINS')
    baseline_path=ROOT/'evidence/betasim-g3-reader/merge04/entry01.json';baseline=json.loads(baseline_path.read_bytes())
    for rows in (baseline['frozenSourceFiles'],baseline['failedSlotFiles']):
        # Parent baseline maps contain direct SHA strings or metadata mappings.
        for name,row in rows.items():
            if isinstance(row,dict)and 'sha256'not in row:
                for child,h in row.items():
                    expected=h['sha256']if isinstance(h,dict)else h
                    if sha((ROOT/child).read_bytes())!=expected:raise ValueError('QA_FAILED_SLOT_CHANGED:'+child)
            else:
                expected=row['sha256']if isinstance(row,dict)else row
                if sha((ROOT/name).read_bytes())!=expected:raise ValueError('QA_FROZEN_CHANGED:'+name)
    native_path=ROOT/'evidence/betaandroid01/fresh-native-build01.json'
    native_sha=sha(native_path.read_bytes())
    if native_sha!='6be6215e2af4c6da1211bd26c9e8f6005493094792000d6451e8f194bf2b1971':raise ValueError('QA_NATIVE_ORIGINAL_RECEIPT')
    def ref(path):return{'path':str(path.relative_to(ROOT)),'bytes':path.stat().st_size,'sha256':sha(path.read_bytes())}
    OUT.mkdir(parents=True,exist_ok=True)
    report={
        'format':'aeris-g3merge-independent-qa','version':1,'status':'PASS_CODE_REPLAY_ONLY',
        'observedUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'elapsedHostNs':time.monotonic_ns()-started,'testCount':result.testsRun,
        'failures':0,'errors':0,'testOutput':stream.getvalue(),
        'testSource':ref(HERE/'test_qa.py'),'verifierSource':ref(Path(__file__).resolve()),
        'derivation':ref(derive_path),'sourceCount':len(derive['sourceSHA256']),
        'productInputCount':len(graph['pins']),'nativeReceipt':ref(native_path),
        'frozenBaseline':ref(baseline_path),'readers':readers,
        'runtimeContract':{'sourceFiles':closure['sourceFiles'],'allOtherRuntimeGatesStillRequired':True},
        'testedBoundaries':[
            'new candidate/5actor/resource40MiB and exact40+1 refusal',
            'realhelperCAS and40MiB enforcement with immutablehistoricalclassification',
            '6MiBforecast and all21 actualrequestedrole slots',
            'bothfailed38+38/currentmetadata, all3escrows and all3diagnostic roots actual st_blocks',
            'mockclosedinstall/currentbyte counted, nextunusedSDKslot allowed, occupiedslot rejected',
            '8actualsource_pin/read_index inputs including self/sourcecode/dynamicreplay receiver/spec',
            'sourceorigin/function/literal drift, omittedregistry, wrongreceiver/spec and oldcandidate refused',
            'root andpreGuardian realreader refusal beforehistory/Popen/profile/dispatch',
            'exactthree-tokenpatch andfresh/native17/G3/package MRO unifiedselectedcommandcore',
            'actualspecADB argv shapes +root2000/root/wait/UID0/rawreceipts, nonzero/stderr/oversize andunauthorizedinstall refused'],
        'fixtureSeams':[
            'OS child/anonymouspipe replacement only; no real Android actors',
            'mockOnly MetadataBudget and temporary namespace routing; realBudget/Escrow/OnceStore',
            'synthetic sourceowner manifest pins; genuine loadedreader/body/hash checks',
            'temporarymetadata filesystem/sourceinput routing; genuineInventory constructor/traversal/allocation',
            'rootordering negative stubs candidate load/module-root only; realgraph/contracts/readers',
            'fresh class extracted from exactnewadapter source; transport-only declaredbound, noinstallpermission'],
        'historicalClassificationNote':'Pinned helper-build classification says ARTIFACT32M; it is historical text, notcurrentenforcement. Actualcurrenthelperbound tested40MiB.',
        'sourceDefectsIdentified':0,'productionSourceFixRoundsRequestedByIndependentQA':0,
        'qualification':'NOT_ANDROID_QUALIFICATION_NOT_HOST_ADMISSION',
        'actorsStarted':False,'APKRebuilt':False,'newSoftwareSigned':False,
        'executionAuthorized':False,'flightAcceptance':False,
        'notRun':['Android/emulator','SDKcoldboot exit0','G1native','SITL','10minuteintegrated'],
        'allExistingGuardsRequired':True,'ENDUREHistoryChanged':False}
    full=put('verification01.json',report)
    gate={'format':'aeris-g3merge-independent-packaging-gate','version':1,'status':'PASS',
        'scope':'EXACT_SOURCE_CODE_MOCK_REAL_READERS_ONLY_NOT_ANDROID_ACCEPTANCE',
        'sourceSHA256':derive['sourceSHA256'],'productSourceSHA256':graph['pins'],
        'nativeBuildReceiptSHA256':native_sha,'fullQAReport':full,
        'actorsStarted':False,'executionAuthorized':False,'flightAcceptance':False,
        'allExistingRuntimeAndResourceGatesStillRequired':True}
    seal=put('packaging-gate01.json',gate)
    print(json.dumps({'status':'PASS_CODE_REPLAY_ONLY','testCount':result.testsRun,'report':full,'seal':seal}))
if __name__=='__main__':main()
