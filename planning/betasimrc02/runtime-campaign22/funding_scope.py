"""Source-held cold qualification tranche, not a 21-mission funding claim."""
import hashlib,json,re
SCOPE='RUNTIME_CAMPAIGN22_FRESH1'
NORMAL_BYTES=8192
FAILURE_BYTES=140*1024
FINAL_BYTES=8192
CONTROL_PROFILE_BYTES=4096
FINAL_PROFILE_BYTES=4096
FAILURE_PROFILE_BYTES=136*1024
DIAGNOSTIC_CAP=1164*1024
AUTHORIZATION_PATH='delivery/TIP-RUNTIME-CAMPAIGN22.md'
AUTHORIZATION_SHA256='f0dea39f0a0cc70c5faf4b66f38a3fb1574c5e2b192d38163c8cccbe47231e8b'

def funded_roles():
 return ('fresh-install',)

def require_funded_role(role):
 if type(role)is not str:raise ValueError('BUDGET20_SCOPE_ROLE_TYPE')
 if role not in funded_roles():raise ValueError('BUDGET20_SCOPE_ROLE_NOT_FUNDED:'+role[:64])
 return role

def require_through(role):
 return require_funded_role(role)

def context(candidate,profile_sha,audit_sha):
 for value in(candidate,profile_sha,audit_sha):
  if type(value)is not str or re.fullmatch('[a-f0-9]{64}',value)is None:raise ValueError('BUDGET20_CONTEXT_FIXED_SHA')
 return {'format':'aeris-runtime-campaign22-diagnostic-context','version':1,'qualificationScope':SCOPE,
  'auditReceiptSHA256':audit_sha,'candidateSHA256':candidate,'profileSHA256':profile_sha,'roles':list(funded_roles())}

def canonical(value):
 return (json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()

def scope_profile():
 # These are the existing per-role original administrative bounds. Their sum
 # includes each intent/result encoding AND original normal stdout bytes.
 role_bytes=(2048,)
 combined=sum(role_bytes)+512
 if combined!=2560:raise ValueError('BUDGET20_SOURCE_COMBINED_PROFILE')
 normal=((combined+4095)//4096+1)*4096
 if normal!=NORMAL_BYTES:raise ValueError('BUDGET20_TWOFILE_PHYSICAL_PROFILE')
 return {'format':'aeris-genesis17-funded-qualification-scope','version':1,'scope':SCOPE,
  'roles':list(funded_roles()),'normalCombinedLogicalAndEncodedBytes':combined,
  'normalPhysicalBytes':normal,'failurePhysicalBytes':FAILURE_PROFILE_BYTES,'finalPhysicalBytes':FINAL_PROFILE_BYTES,
  'futurePhysicalBytes':max(normal,FAILURE_PROFILE_BYTES)+FINAL_PROFILE_BYTES,'diagnosticCapBytes':DIAGNOSTIC_CAP,
  'controlTypedProfileBytes':CONTROL_PROFILE_BYTES,'terminalTypedProfileBytes':FINAL_PROFILE_BYTES,
  'failedCohortTypedProfileBytes':FAILURE_PROFILE_BYTES,'originalCohortFailurePhysicalHardBytes':FAILURE_BYTES,'originalFinalLogicalHardBytes':FINAL_BYTES,
  'rawCaptureHardBytes':131072,'resultHardBytes':8192,'resultProfileBytes':4096,
  'freshReceiptBytes':0,'oldEvidenceCreditBytes':0,'failedOwnerRefundBytes':0,
  'globalMetadataScope':'UNCHANGED_FULL_21_ROLE_OWNER_CONTROL_PENDING_EMERGENCY_GUARDS',
  'normalAndFailureMutuallyExclusiveFirstRole':True,'failureIncludesContextIntentAndRaw':True,'nativeOrMissionExecutionFunded':False,'actorsAuthorized':False}

def initial_funding(allocated):
 if type(allocated)is not int or not 0<=allocated<=DIAGNOSTIC_CAP:raise ValueError('BUDGET20_TYPED_ALLOCATION')
 profile=scope_profile();required=profile['futurePhysicalBytes']
 return {**profile,'actualBytes':allocated,'projectedBytes':allocated+required,
  'admitted':allocated+required<=DIAGNOSTIC_CAP}

def permission_provenance():
 return {'format':'aeris-source-held-diagnostic-amendment','version':1,
  'oldBytes':1152*1024,'additionalBytes':12*1024,'newBytes':DIAGNOSTIC_CAP,
  'authorizationRef':{'path':AUTHORIZATION_PATH,'sha256':AUTHORIZATION_SHA256},
  'authorizationKind':'EXPLICIT_CHAT_PERMISSION_RECORDED_IN_SOURCE_HELD_TIP_NOT_CRYPTOGRAPHIC_RUNTIME_AUTHORITY',
  'historical1152AuthorizationRef':{'path':'evidence/betasim-g3-life/boot08/diagnostic1152-authorization01.json','sha256':'7f14da2e66e0d81c707f11c57f96a62af0d5ce2c11ef2d297a00c9fe9969098a'},
  'liveAuthorizationFileCreated':False,'otherGuardsChanged':False}
