"""Existing-domain admission from original commands, never installation/rotation."""
import hashlib,json
from .application09 import PACKAGE
from .once_reader import read_ref,unique
from .status15_reader import command
from .candidate import canonical

def need(v,n):
 if not v:raise ValueError('DOMAIN_CONTRACT_'+n)
def verify(root,ref,manifest):
 need(type(ref)is dict,'REFERENCE_REQUIRED_BEFORE_ACTIVITY')
 from .product_native09 import verify_application_original
 verify_application_original(root,ref,manifest)
 proof=json.loads(read_ref(root,ref),object_pairs_hook=unique)
 # The shared verifier retains every legacy branch. Its original command
 # reader already requires exit0, complete capture, empty stderr and membership.
 need(proof['applicationId']==PACKAGE and proof['serial']=='emulator-5582'and proof['candidateSHA256']==hashlib.sha256(canonical(manifest)).hexdigest(),'EXACT_SELECTED_DOMAIN')
 need(proof['sourceSHA256']==manifest['native']['sourceSHA256']and proof['APKSHA256']==manifest['native']['APK_SHA256']and proof['privateFilesDirectory']=='/data/user/0/'+PACKAGE+'/files'and proof.get('noAuthorityRestore')is True,'EXACT_APK_PRIVATE_DOMAIN')
 if proof.get('bindingKind')=='FRESH_PRESENT_ORIGINALS':
  need(proof.get('installRef')is None and proof.get('noInstallClearReset')is True,'NO_INSTALL_OR_RESET')
  presence=json.loads(read_ref(root,proof['presenceObservationRef']),object_pairs_hook=unique);need(presence['classification']=='PRESENT','PRESENT_ONLY')
  row,_,remote,raw=command(root,proof['coldBeforeRef']);need(remote==['sh','-c','if pidof '+PACKAGE+' >/dev/null; then echo RUNNING; else echo ABSENT; fi']and raw==b'ABSENT\n','COLD_BEFORE_BIND')
  pathrow,_,_,_=command(root,proof['installedPathRef']);privrow,_,_,_=command(root,proof['actualPrivateDirectoryCommandRef']);need(row['endedHostNs']<=pathrow['startedHostNs']<=privrow['endedHostNs'],'CAUSAL_DOMAIN_OBSERVATIONS')
 return proof

def bind_existing(owner,case,*,deadline_ns):
 probe=case['native'];d=case['device'];need(getattr(probe,'application_domain_ref',None)is None and probe.latest is None,'ONE_BIND_BEFORE_ACTIVITY')
 cold=d._cold_absence(deadline_ns);presence=d.package_presence(deadline_ns=deadline_ns);need(presence['classification']=='PRESENT','SELECTED_PACKAGE_REQUIRED')
 path,apk=d._installed_sha(owner.manifest['native']['APK_SHA256'],deadline_ns)
 private=d.command(['shell','run-as',PACKAGE,'pwd','-P'],deadline_ns=deadline_ns,maximum_bytes=256);need(private==('/data/user/0/'+PACKAGE+'\n').encode(),'ACTUAL_PRIVATE_PATH')
 proof={'format':'aeris-root-observed-development-application-domain','version':1,'bindingKind':'FRESH_PRESENT_ORIGINALS','applicationId':PACKAGE,'privateFilesDirectory':'/data/user/0/'+PACKAGE+'/files','serial':d.serial,'sourceSHA256':owner.manifest['native']['sourceSHA256'],'APKSHA256':owner.manifest['native']['APK_SHA256'],'candidateSHA256':owner.digest,'presenceObservationRef':d.last_presence_ref,'presenceClassification':'PRESENT','installRef':None,'pathVerificationBasis':'PREINSTALL_PRESENT_PATH_VERIFICATION','coldBeforeRef':cold,'installedPathRef':path,'installedSHARef':apk,'actualPrivateDirectoryCommandRef':d.last_command_ref,'nativeReportedApplicationId':False,'noInstallClearReset':True,'noAuthorityRestore':True}
 ref=d.store.receipt('application-domain-fresh-observation.json',proof);verify(d.root,ref,owner.manifest)
 probe.application_domain=proof;probe.application_domain_ref=ref;return ref
