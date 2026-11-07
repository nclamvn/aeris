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
 need((is_role(owner.root.name,'fresh-install')if enabled()else owner.root.name=='m1905')and proof.get('activityStarted')is False and proof.get('activityReady')is True,'COLD_SCOPE')
 ref=proof['initial'];need(set(ref)=={'name','sha256'}and ref['name']=='fresh-install-cold-verification.json','EXACT_COLD_REF')
 path=owner.root/'reports'/ref['name'];raw=path.read_bytes();need(0<len(raw)<=32768 and not path.is_symlink()and hashlib.sha256(raw).hexdigest()==ref['sha256'],'COLD_REF_SHA')
 initial=json.loads(raw);before=owner.root/'reports/fresh-install-pre-activity.json';need(before.is_file()and not before.is_symlink()and before.stat().st_size<=32768,'PRE_ACTIVITY_REF')
 pre=json.loads(before.read_bytes())
 for q in(initial,pre):
  need(q['candidateSHA256']==owner.digest and q['APKSHA256']==owner.manifest['native']['APK_SHA256']and q['APKSourceSHA256']==owner.manifest['native']['sourceSHA256']and q['package']=='vn.rtr.aeris.betasim09'and q['serial']=='emulator-5582'and q['profileName']=='aeris-beta-m1'and q['authorityRestorable']is False and q['flightAcceptance']is False and q['activityStarted']is False,'ORIGINAL_SCOPE')
 need(initial['registryHead']==pre['registryHead']and initial['authorizationSHA256']==pre['authorizationSHA256']and initial['coldReplay']['privateTARSHA256']==pre['coldReplay']['privateTARSHA256'],'SAME_COLD_REGISTRY_AND_TAR')
 if enabled():
  derived=genesis_anchor();need(derived['candidateSHA256']==owner.digest and derived['registryHead']==initial['registryHead'],'CURRENT_RELEASE_RAW_GENESIS')
 return{'coldGenesisVerified':True,'flightAcceptance':False,'authorityRestorable':False}
