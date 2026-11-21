"""Read-only review of a consumed bootstrap prefix; no fence/repair/refund."""
import hashlib,importlib.util,json,os,subprocess,sys
from pathlib import Path
R=Path(__file__).resolve().parents[2];A=Path(__file__).resolve().parent;capture=R/'evidence/betarc01/reports/native-console03-supervisor.terminal';terminal=json.loads(capture.read_bytes());case=R/'evidence/betarc01/m7201';registry=R/'evidence/betarc01/reports/native-console03-ownership';escrow=R/'evidence/betarc01/release-runtime-native-console03';profile=R/'.local/betaintegrated01/betasim-runtime-native-console03'
assert terminal['rootExit']==1 and terminal['captureComplete']is True and terminal['candidateSHA256']=='b2efcc484696e60b45a69db85201d1f57a5d0860bee938b92455b58e0d045e7e'
refs=[]
for stream in('stdout','stderr'):
 p=capture.with_suffix('.'+stream);raw=p.read_bytes();row=terminal['raw'][stream];assert row['offset']==0 and row['bytes']==len(raw)and row['sha256']==hashlib.sha256(raw).hexdigest();refs.append({'path':str(p.relative_to(R)),'bytes':len(raw),'sha256':row['sha256']})
text=capture.with_suffix('.stderr').read_text();assert "TimeoutError: PUBLICATION_TOTAL_DEADLINE"in text and 'Escrow(metadata_root()'in text and "No such file or directory: 'metadata-ledger.json'"in text
absence={}
for name in('rootPID','controllerPID'):
 pid=terminal[name]
 try:os.kill(pid,0)
 except ProcessLookupError:absence[name]={'pid':pid,'currentDisposition':'ABSENT'}
 else:raise AssertionError('producer present '+name)
assert not escrow.exists()and not(case/'metadata-budget/metadata-ledger.json').exists()
profileFiles={str(p.relative_to(R)):dict(bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())for p in profile.rglob('*')if p.is_file()};assert {Path(p).name for p in profileFiles}=={'aeris-beta-m1.ini','config.ini'}
files={str(p.relative_to(R)):dict(bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())for p in case.rglob('*')if p.is_file()};assert list(files)==['evidence/betarc01/m7201/metadata-budget/metadata-ledger.lock']and next(iter(files.values()))['bytes']==0
prepared=json.loads((registry/'PREPARED.json').read_text());sealed=json.loads((registry/'SEALED.json').read_text());committed=json.loads((registry/'COMMITTED.json').read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert prepared['binding']==sealed['binding']==committed['binding']and prepared['binding']['supervisor']['pid']==terminal['rootPID']and sealed['preparedSHA256']==sha(registry/'PREPARED.json')and committed['sealedSHA256']==sha(registry/'SEALED.json')and prepared['registryChargeBytes']==20480
spec=importlib.util.spec_from_file_location('protected_final',R/'planning/beta-sim-integrated02/baseline.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);protected,missing,changed=m.audit();assert not missing and not changed
sys.path.insert(0,str(R/'planning/native-console03'))
from sealed_selection import selection
with selection()as(_,source):
 from aeris_runtime import failed_owner as f
 p=f.proof();owner,line=f.handoff_owner((R/p['ledgerPath']).read_bytes(),p['escrowSHA256'],0);assert len(owner['inFlight'])==45 and line['quarantineBytes']==6563842 and line['refundBytes']==0
 raw=failure_source=source['aeris_runtime/product_runtime.py'].decode();start=raw.index(' def bootstrap');stop=raw.index('\n def ',start+5);body=raw[start:stop];assert body.index('self.claim_baseline()')<body.index('self.guardian=')
 result={'status':'INDEPENDENT_FAILED_BOOTSTRAP_PREFIX_PRESERVED_NOT_READY','candidateSHA256':terminal['candidateSHA256'],'rootRuntimeEntered':True,'writerRegistryCommitted':True,'registryChargeBytesOriginalNoRefund':20480,'failure':'PUBLICATION_TOTAL_DEADLINE_AT_ESCROW_CLAIM_WITH_2000ms_ENTRY_BUDGET','rootExit':1,'captureComplete':True,'rootStderrBytes':terminal['raw']['stderr']['bytes'],'producerDisposition':absence,'slotFiles':files,'ledgerExists':False,'escrowExists':False,'AVDProfileExists':True,'AVDProfileFiles':profileFiles,'AVDProfileDisposition':'CONFIG_PREPARED_BEFORE_ESCROW_FAILURE_NO_SDK_BOOT;PRESERVE_DO_NOT_REUSE_AS_FRESH','SDKStarted':False,'AndroidStarted':False,'APKInstallAttempted':False,'ActivityStarted':False,'SITLStarted':False,'sourceBasisForNoSDK':'claim_baseline fails before Guardian construction/start in exact selected bootstrap body; no Guardian/session/raw SDK created; profile config prepared by baseline step before failure','sourceBootstrapSHA256':hashlib.sha256(source['aeris_runtime/product_runtime.py']).hexdigest(),'oldUncertainLeaseCount':45,'oldUncertainLeaseBytes':6563842,'refundBytes':0,'registryMayBeReused':False,'slotMayBeReused':False,'automaticRepairArchiveOrRerun':False,'protectedFilesChecked':len(protected),'protectedMissing':0,'protectedSHAChanged':0,'evidence':refs}
(A/'failed-m7201-independent.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
