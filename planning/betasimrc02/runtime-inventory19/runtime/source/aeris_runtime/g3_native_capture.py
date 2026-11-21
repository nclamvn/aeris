"""Capture-only native IO, cold byte verification after SDK exit0.

No extra TAR, domain, journal credit or implicit close is introduced. The public
UI must already have genuinely closed input before this one original export.
"""
import copy,hashlib,json,time
from .metadata_budget import encoded
from .g3_lifecycle import need,ref

def capture_closed(owner,case):
 need(not case.get('g3ClosedNativeCapture'),'ONE_NATIVE_CAPTURE_NO_RETRY')
 probe=case['native'];device=case['device'];probe.status(deadline_ns=time.monotonic_ns()+15_000_000_000)
 snapshot=copy.deepcopy(probe.latest);inp=snapshot['input'];j=inp['journal']
 need(inp['closed']is True and inp['pending']is False and inp['configured']is False and inp['failed']is False and j['durablyDrained']is True,'CURRENT_NATIVE_GENUINE_CLOSED_BEFORE_EXPORT')
 device._check_budget_actor()
 with device.budget.operation({'commands':32769,'command_receipts':12288}):
  export=device._export_private(case['context']['run'],case['root']/'native-closed.tar',deadline_ns=time.monotonic_ns()+60_000_000_000,product_full_closed=True)
 need(export.get('captureComplete')is True,'NATIVE_CAPTURE_COMPLETE')
 value={'format':'aeris-g3-native-closed-capture','version':1,'candidateSHA256':owner.digest,'context':case['context'],'export':export,'nativeObservationRef':probe.last_ref,'snapshot':snapshot,'historicalSnapshots':[x['snapshot']for x in probe.archived_lifecycles],'authorityRestorable':False,'coldVerificationPending':True}
 owner.write('g3-native-closed-capture.json',value);case['g3ClosedNativeCapture']=value
 return value

def finish_closed(owner,case):
 need(owner.closed and owner.guardian_close_result.get('normalSDKAndGuardianExitZero')is True,'NATIVE_COLD_AFTER_SDK_EXIT0')
 from .once_reader import read_ref,unique
 from .status15_reader import journal
 from .product_native09 import verify_input_tar,validate
 from .fresh_storage import replay
 c=case['g3ClosedNativeCapture'];need(c['candidateSHA256']==owner.digest and c['context']==case['context'],'NATIVE_CAPTURE_CONTEXT')
 device=case['device'];snapshot=c['snapshot'];observation=journal(device.store.root,c['nativeObservationRef'],'request')
 original=read_ref(device.store.root,observation['snapshotRef']);ack=json.loads(read_ref(device.store.root,observation['ACKRef']),object_pairs_hook=unique)
 need(json.loads(original,object_pairs_hook=unique)==snapshot and observation['readonly']is True and observation['authorityGranted']is False and observation['actualPID']==snapshot['pid']and observation['sourceSHA256']==owner.manifest['native']['sourceSHA256']and observation['APKSHA256']==owner.manifest['native']['APK_SHA256'],'CURRENT_NATIVE_ORIGINAL_STATUS_CONTEXT')
 validate(snapshot,ack,source=owner.manifest['native']['sourceSHA256'],pid=snapshot['pid'],nonce=snapshot['requestNonce'],protocol_sha=owner.manifest['native'].get('productProtocolSHA256'))
 need(ack['sha256']==hashlib.sha256(original).hexdigest()and ack['bytes']==len(original),'CURRENT_NATIVE_ORIGINAL_ACK_SHA')
 proof=verify_input_tar(c['export'],snapshot,c['historicalSnapshots'])
 selected=[snapshot['input']['journal']['generation']];storage=replay(owner,c['export'],case['storageAnchorRC02'],selected)
 return {'status':'INTERRUPTED_NATIVE_ORIGINALS_VERIFIED_NOT_NORMAL_CLOSE','nativeExport':c['export'],'nativeTARRef':ref(owner.root,__import__('pathlib').Path(c['export']['path']),192*2**20),'registryHead':storage['registryHead'],'unknownGenerations':list(case['storageAnchorRC02'].get('unknownGenerations',[])),'closedGenerations':selected,'archiveAuthorized':False,'authorityRestorable':False,'journal':proof,'captureRef':ref(owner.root,owner.root/'reports/g3-native-closed-capture.json'),'flightAcceptance':False}
