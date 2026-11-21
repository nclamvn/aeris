"""The real constructor and real owner, with no context entry/actor/start writes."""
import hashlib,json,sys,importlib,time
from pathlib import Path
A=Path(__file__).resolve().parent;REPO=A.parents[2]
sys.path[:0]=[str(REPO/'planning/native-e2e01r4'),str(A)]
from sealed_selection import selection,HERE,PIN,BASE_PATH
from candidate_assets import candidate_apk
with selection()as(base,s):
 from aeris_runtime.product_runtime import WorkbenchRuntime
 from aeris_runtime.fresh_transport import candidate_apk as old_apk
 protocol=importlib.import_module('planning.betaandroid01.fresh.runner')
 root=REPO/'evidence/betarc01/m7001';before={str(p):hashlib.sha256(p.read_bytes()).hexdigest()for p in root.rglob('*')if p.is_file()}
 owner=WorkbenchRuntime(HERE/'polygon-capsule.zip',PIN,evidence=root,planning=REPO/'planning/betarc01',spec=HERE/'emulator-spec.json',seconds=180)
 assert owner.candidate==BASE_PATH and owner.candidate_archive==HERE/'polygon-capsule.zip'and owner.budget is None and owner.guardian is None
 wrong=old_apk(owner);correct=candidate_apk(owner)
 assert not wrong.exists()and correct==HERE/PIN/'native.apk'and correct.is_file()
 fields=dict(candidate_sha=owner.digest,apk=correct,apk_sha=owner.manifest['native']['APK_SHA256'],certificate_sha='1'*64,source_sha=owner.manifest['native']['sourceSHA256'],profile_sha='2'*64,profile_proof_sha='3'*64,profile_name='aeris-beta-m1',code_uid=None,expected_boot='12345678-1234-1234-1234-123456789abc',attempt_nonce='4'*32,adb=str(REPO/'.local/native86-android/sdk/platform-tools/adb'))
 contract=protocol.Contract(**fields);actual=protocol._verify_apk(contract);assert actual[2]==156275
 after={str(p):hashlib.sha256(p.read_bytes()).hexdigest()for p in root.rglob('*')if p.is_file()};assert before==after
 result={'status':'PASS_REAL_WORKBENCHRUNTIME_OWNER_AND_REAL_APK_NO_ACTORS','actualOwnerClass':str(type(owner)),'compatibilitySourceDir':str(owner.candidate),'selectedExecutableArchive':str(owner.candidate_archive),'oldWrongPath':str(wrong),'correctPath':str(correct),'APKRealByteSHA':hashlib.sha256(correct.read_bytes()).hexdigest(),'originalFailureReproduced':True,'realContractAndAPKReaderPass':True,'ownerContextEntered':False,'budgetCreated':False,'guardianStarted':False,'oldEvidenceSHAChanged':False,'bootAndCertificateShapeFields':'SYNTHETIC_FOR_CONSTRUCTOR_ONLY_NOT_RUNTIME_QUALIFICATION'}
 (A/'actual-owner-mock.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
