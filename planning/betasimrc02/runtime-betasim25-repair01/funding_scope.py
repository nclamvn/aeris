"""Source-held cold qualification tranche, not a 21-mission funding claim."""
import hashlib,json,re
SCOPE='BETA_SIM25_FULL21'
NORMAL_BYTES=8192
FAILURE_BYTES=148*1024
FINAL_BYTES=8192
CONTROL_PROFILE_BYTES=16384
FINAL_PROFILE_BYTES=4096
FAILURE_PROFILE_BYTES=144*1024
DIAGNOSTIC_CAP=1608*1024
AUTHORIZATION_PATH='planning/betasim25/TIP.md'
AUTHORIZATION_SHA256='d0df7769e6c1d34ffaccf3da7de9d4de26d5e024a7fc1051584ee8d4057a5048'

def funded_roles():
 return ('fresh-install', 'sdk-first', 'sdk-second', 'native-gate', 'unused-maintenance', 'polygon', 'corridor', 'polygon-1', 'archive-auto-first', 'polygon-2', 'polygon-3', 'corridor-1', 'archive-auto-second', 'corridor-2', 'corridor-3', 'archive-auto-third', 'link-loss', 'ap-reboot', 'ap-observation', 'native-restart', 'integrated')

def require_funded_role(role):
 if type(role)is not str:raise ValueError('BUDGET20_SCOPE_ROLE_TYPE')
 if role not in funded_roles():raise ValueError('BUDGET20_SCOPE_ROLE_NOT_FUNDED:'+role[:64])
 return role

def require_through(role):
 return require_funded_role(role)

def context(candidate,profile_sha,audit_sha):
 for value in(candidate,profile_sha,audit_sha):
  if type(value)is not str or re.fullmatch('[a-f0-9]{64}',value)is None:raise ValueError('BUDGET20_CONTEXT_FIXED_SHA')
 return {'format':'aeris-runtime-betasim25-diagnostic-context','version':1,'qualificationScope':SCOPE,
  'auditReceiptSHA256':audit_sha,'candidateSHA256':candidate,'profileSHA256':profile_sha,'roles':list(funded_roles())}

def canonical(value):
 return (json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()

def scope_profile():
 from .factored_control import bounds
 proof=bounds();normal=60*1024
 return {'format':'aeris-betasim25-funded-campaign-scope','version':1,'scope':SCOPE,'roles':list(funded_roles()),
  'normalPhysicalBytes':normal,'failurePhysicalBytes':FAILURE_PROFILE_BYTES,'finalPhysicalBytes':FINAL_PROFILE_BYTES,
  'futurePhysicalBytes':proof['wholePhysicalMaximumBytes'],'wholeMilestoneFuturePhysicalBytes':2*proof['wholePhysicalMaximumBytes'],'maximumReservedCohorts':3,'diagnosticCapBytes':DIAGNOSTIC_CAP,
  'controlTypedProfileBytes':CONTROL_PROFILE_BYTES,'terminalTypedProfileBytes':FINAL_PROFILE_BYTES,
  'failedCohortTypedProfileBytes':FAILURE_PROFILE_BYTES,'authorizedCohortPhysicalHardBytes':FAILURE_BYTES,'originalFinalLogicalHardBytes':FINAL_BYTES,
  'rawCaptureHardBytes':131072,'cohortRawHardBytes':131072,'resultHardBytes':8192,'resultProfileBytes':4096,
  'freshReceiptBytes':0,'oldEvidenceCreditBytes':0,'failedOwnerRefundBytes':0,
  'globalMetadataScope':'UNCHANGED_FULL_21_ROLE_OWNER_CONTROL_PENDING_EMERGENCY_GUARDS',
  'normalPrefixAndFailureShareGlobalRawQuota':True,'quotaExhaustionIncompleteStop':True,
  'sourceControlBound':proof,'actorsAuthorized':False}

def initial_funding(allocated):
 if type(allocated)is not int or not 0<=allocated<=DIAGNOSTIC_CAP:raise ValueError('BUDGET20_TYPED_ALLOCATION')
 profile=scope_profile();required=profile['wholeMilestoneFuturePhysicalBytes']
 return {**profile,'perCohortFuturePhysicalBytes':profile['futurePhysicalBytes'],'futurePhysicalBytes':required,'actualBytes':allocated,'projectedBytes':allocated+required,
  'admitted':allocated+required<=DIAGNOSTIC_CAP}

def permission_provenance():
 return {'format':'aeris-betasim25-global-diagnostic-policy','version':1,
  'oldBytes':1164*1024,'additionalBytes':444*1024,'newBytes':DIAGNOSTIC_CAP,
  'maximumCohorts':3,'perCohortBytes':148*1024,'repairCohortsReservedNotAuthorized':2,
  'authorizationRef':{'path':AUTHORIZATION_PATH,'sha256':AUTHORIZATION_SHA256},
  'authorizationKind':'EXPLICIT_CHAT_GLOBAL1608K_PERMISSION_NOT_RUNTIME_AUTHORITY',
  'originalHistoricalPermission':{'path':'delivery/TIP-RUNTIME-CAMPAIGN22.md','sha256':'f0dea39f0a0cc70c5faf4b66f38a3fb1574c5e2b192d38163c8cccbe47231e8b'},
  'oldEvidenceCreditBytes':0,'failedOwnerRefundBytes':0,'oldRootImmutableInPlace':True,
  'oldAndNewChargedToMetadataAndDisk':True,'liveAuthorizationFileCreated':False,
  'otherGuardsChanged':False,'actorsAuthorized':False}
