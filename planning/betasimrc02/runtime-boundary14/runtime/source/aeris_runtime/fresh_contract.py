"""Exact source-held fresh build and cold administrative closure, never flight."""
from pathlib import Path
import hashlib,json,zipfile,io
from .paths import PACKAGE_ROOT
def need(v,n):
 if not v:raise ValueError('FRESH_CONTRACT_'+n)
def verify_fresh_native(receipt,archive,apk):
 held=json.loads((PACKAGE_ROOT/'assets/fresh-native-source.json').read_bytes())
 need(receipt['sourcePins']==held['sourcePins']and receipt['sourceSHA256']==held['sourceSHA256']and
  receipt['sha256']==held['APK_SHA256']and receipt['inputArchiveSHA256']==held['inputArchiveSHA256'],'EXACT_HELD_BUILD')
 need(hashlib.sha256(archive).hexdigest()==held['inputArchiveSHA256'],'EXACT_ARCHIVE')
 with zipfile.ZipFile(io.BytesIO(apk))as z:
  identity=json.loads(z.read('assets/source-identity.json'))
  need(identity.get('freshRegistry17')is True and b'Lvn/rtr/aeris/mission/FreshRegistryReceiver17;'in z.read('classes.dex'),'PACKAGED_FRESH_RECEIVER')
def verify_fresh_cold_close(owner,proof):
 from .integrated_release import enabled,genesis_anchor
 from .release_plan_h13 import is_role
 need(enabled()and is_role(owner.root.name,'fresh-install'),'COLD_ROLE_SCOPE')
 need(type(proof)is dict and set(proof)=={'initial','coldGenesisVerified','activityReady','activityStarted','activityPermitCreated','authorityRestorable','flightAcceptance'},'EXACT_COLD_TERMINAL_SHAPE')
 need(proof['coldGenesisVerified']is True and all(proof[k]is False for k in ('activityReady','activityStarted','activityPermitCreated','authorityRestorable','flightAcceptance')),'COLD_NO_ACTIVITY_PERMIT_OR_AUTHORITY')
 ref=proof['initial'];need(type(ref)is dict and set(ref)=={'name','sha256'}and ref['name']=='fresh-install-cold-verification.json','EXACT_COLD_REF')
 path=owner.root/'reports'/ref['name'];need(not any(p.is_symlink()for p in[path,*path.parents])and path.is_file()and 0<path.stat().st_size<=32768,'COLD_REF_REGULAR_BOUND')
 raw=path.read_bytes();need(hashlib.sha256(raw).hexdigest()==ref['sha256'],'COLD_REF_SHA');initial=json.loads(raw)
 need(not(owner.root/'reports/fresh-install-pre-activity.json').exists(),'COLD_NO_PRE_ACTIVITY_PERMIT_ARTIFACT')
 need(initial['candidateSHA256']==owner.digest and initial['APKSHA256']==owner.manifest['native']['APK_SHA256']and initial['APKSourceSHA256']==owner.manifest['native']['sourceSHA256']and initial['package']=='vn.rtr.aeris.betasim09'and initial['serial']=='emulator-5582'and initial['profileName']=='aeris-beta-m1'and initial['authorityRestorable']is False and initial['flightAcceptance']is False and initial['activityStarted']is False,'ORIGINAL_SCOPE')
 # Replays original command streams, exact bootstrap authorization and private
 # TAR, plus preboot/guardian/profile/attempt/boot joins. A flag is not proof.
 derived=genesis_anchor()
 need(derived['candidateSHA256']==owner.digest and derived['registryHead']==initial['registryHead']and derived['authorizationSHA256']==initial['authorizationSHA256']and derived['kernelBootUUID']==initial['kernelBootUUID']and derived['privateTARSHA256']==initial['coldReplay']['privateTARSHA256']and derived['ownedProfileProofSHA256']==initial['ownedProfileProofSHA256']and derived['profileSHA256']==initial['profileSHA256'],'CURRENT_RELEASE_RAW_GENESIS')
 return {'coldGenesisVerified':True,'activityReady':False,'activityPermitCreated':False,'flightAcceptance':False,'authorityRestorable':False}
