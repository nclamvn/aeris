"""Real legacy contract with actual APK bytes, no SDK or Android commands."""
import hashlib,importlib,json,os,tempfile
from pathlib import Path
from types import SimpleNamespace
from sealed_selection import AREA,REPO,BASE_PATH,selection
checks=[]
with selection()as(base,s):
 from aeris_runtime.fresh_transport import candidate_apk
 protocol=importlib.import_module('planning.betaandroid01.fresh.runner')
 native=base['native'];apk=BASE_PATH/'native.apk'
 with tempfile.TemporaryDirectory(prefix='.apk-contract-',dir=AREA)as temp:
  root=Path(temp);digest='48dfc86857ce76bf93ce87614df949789462eae6abbefa1123d798644da159a6';bundle=root/'capsule.zip';bundle.write_bytes((REPO/'planning/native-e2e01r2/runtime/polygon-capsule.zip').read_bytes());assert hashlib.sha256(bundle.read_bytes()).hexdigest()==digest
  owner=SimpleNamespace(candidate=bundle,digest=digest);path=candidate_apk(owner);path.parent.mkdir();os.link(apk,path)
  fields=dict(candidate_sha=digest,apk=path,apk_sha=native['APK_SHA256'],certificate_sha='1'*64,source_sha=native['sourceSHA256'],profile_sha='2'*64,profile_proof_sha='3'*64,profile_name='aeris-beta-m1',code_uid=None,expected_boot='12345678-1234-1234-1234-123456789abc',attempt_nonce='4'*32,adb=str(REPO/'.local/native86-android/sdk/platform-tools/adb'))
  contract=protocol.Contract(**fields);identity=protocol._verify_apk(contract);assert identity[2]==156275;checks.append('actual_contract_and_real_immutable_apk_sha_pass')
  try:protocol.Contract(**{**fields,'apk':bundle/'native.apk'})
  except ValueError as e:assert 'EXACT_CANDIDATE_APK_PATH'in str(e)
  else:raise AssertionError('historical bad path passed')
  checks.append('original_failure_reproduced_by_same_constructor')
  for name,update in [('wrong-parent',{'apk':root/'wrong'/'native.apk'}),('wrong-candidate',{'candidate_sha':'5'*64})]:
   try:protocol.Contract(**{**fields,**update})
   except ValueError:pass
   else:raise AssertionError(name)
  checks.append('wrong_parent_and_wrong_release_refused')
  changed=protocol.Contract(**{**fields,'apk_sha':'5'*64})
  try:protocol._verify_apk(changed)
  except ValueError:pass
  else:raise AssertionError('wrong APK pin passed')
  checks.append('wrong_apk_sha_refused')
  alias=root/'alias';alias.symlink_to(path)
  alias_contract=SimpleNamespace(apk=alias,apk_sha=native['APK_SHA256'])
  try:protocol._verify_apk(alias_contract)
  except ValueError:pass
  else:raise AssertionError('symlink passed')
  checks.append('symlink_refused')
  assert protocol.install_args(path)==('install','--streaming','-R','--user','0',str(path));checks.append('exact_streaming_nonreplacement_install_arguments')
  uses=[]
  for n,raw in s.items():
   if n.endswith('.py')and (b"candidate / 'native.apk'"in raw or b"candidate/'native.apk'"in raw):uses.append(n)
  assert not uses;checks.append('no_legacy_directory_apk_access_remaining_in_selected_source')
 result={'status':'PASS_REAL_APK_CONSTRUCTOR_NO_ANDROID','checks':checks,'APKBytesReal':True,'bootNonceProfileAndCertificateFields':'SYNTHETIC_SHAPE_ONLY_NOT_DEVICE_ATTESTATION','AndroidCommandsExecuted':0,'certificateVerification':'INHERITED_FROM_ORIGINAL_SIGNED_APK_VALIDATION_NOT_THIS_TEST','scratchRemoved':not root.exists(),'guardChanges':False}
 (AREA/'sealed-apk-contract-mock.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
