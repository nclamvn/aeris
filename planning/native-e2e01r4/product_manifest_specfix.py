"""Bind one APK, sealed host, UI projection and SDK profile; no actor startup."""
import hashlib,json,zipfile
from pathlib import Path
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1]
sha=lambda raw:hashlib.sha256(raw).hexdigest()
lock=json.loads((AREA/'release-lock-specfix.json').read_text());native=lock['native'];pin=native['APK_SHA256'];apk=REPO/'evidence/nativejournal17/candidates'/(pin+'.apk');assert sha(apk.read_bytes())==pin
for name,h in native['sourcePins'].items():assert sha((REPO/name).read_bytes())==h
with zipfile.ZipFile(apk)as z:
 identity=json.loads(z.read('assets/source-identity.json'));dex=z.read('classes.dex')
assert identity['sourceSHA256']==native['sourceSHA256']and identity['package']==native['package']and identity['production']is False
assert b'Lvn/rtr/aeris/mission/ProductActivity;'in dex and b'NativeWB02'in dex and b'NativeFlightInput'in dex
ui=json.loads((AREA/'product-ui-binding.json').read_text());assert ui['mockBridgeIncluded']is False and ui['nativeProjection']is True
bundle=REPO/lock['candidatePath'];assert sha(bundle.read_bytes())==lock['candidateSHA256']
supervisor=REPO/lock['supervisor']['path'];assert sha(supervisor.read_bytes())==lock['supervisor']['sha256']
source_files={str(p.relative_to(REPO)):{'sha256':sha(p.read_bytes()),'bytes':p.stat().st_size}for p in [bundle,supervisor,AREA/'runtime/launcher.py',AREA/'runtime/polygon_capsule.py',AREA/'runtime/emulator-spec.json',AREA/'launch_specfix.py',AREA/'product-contract.mjs',apk]}
value={'format':'aeris-synchronized-native-product-preparation','version':1,'status':'PREPARED_CODE_MOCK_ONLY_NOT_NATIVE_ACCEPTANCE','APK':str(apk.relative_to(REPO)),'APK_SHA256':pin,'nativePackage':native['package'],'activity':native['activity'],'nativeSourceSHA256':native['sourceSHA256'],'APKSourceIdentityVerified':True,'nativeSourcePinsVerified':len(native['sourcePins']),'hostCandidateSHA256':lock['candidateSHA256'],'supervisorSHA256':lock['supervisor']['sha256'],'files':source_files,'ui':ui,'guards':lock['guards'],'artifact':lock['artifact'],'qualificationRoles':lock['roles'],'newAPKBuildOrSigning':False,'oldCandidateLogicalBytesChanged':False,'bytePreservingPhysicalStorageOptimization':True,'authorityRestored':False,'userSteering':'AUTHORIZED_ANDROID_SITL_WHEN_SOURCE_AND_HOST_ADMISSION_PASS','runtimeAcceptance':'NOT_CHECKED','physicalHardwareAccepted':False}
(AREA/'product-manifest-specfix.json').write_text(json.dumps(value,sort_keys=True,indent=2)+'\n');print('APK/host/UI/profile identity contract verified; native runtime NOT_CHECKED')
