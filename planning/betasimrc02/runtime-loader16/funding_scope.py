"""Source-held cold qualification tranche, not a 21-mission funding claim."""
import hashlib,json,re
SCOPE='RUNTIME_LOADER16_COLD3'
NORMAL_BYTES=8192
FAILURE_BYTES=140*1024
FINAL_BYTES=8192
DIAGNOSTIC_CAP=1152*1024

def funded_roles():
 return ('fresh-install','sdk-first','sdk-second')

def require_funded_role(role):
 if type(role)is not str:raise ValueError('LOADER16_SCOPE_ROLE_TYPE')
 if role not in funded_roles():raise ValueError('LOADER16_SCOPE_ROLE_NOT_FUNDED:'+role[:64])
 return role

def require_through(role):
 return require_funded_role(role)

def context(candidate,profile_sha,audit_sha):
 for value in(candidate,profile_sha,audit_sha):
  if type(value)is not str or re.fullmatch('[a-f0-9]{64}',value)is None:raise ValueError('LOADER16_CONTEXT_FIXED_SHA')
 return {'format':'aeris-runtime-loader16-diagnostic-context','version':1,'qualificationScope':SCOPE,
  'auditReceiptSHA256':audit_sha,'candidateSHA256':candidate,'profileSHA256':profile_sha,'roles':list(funded_roles())}

def canonical(value):
 return (json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()

def scope_profile():
 # These are the existing per-role original administrative bounds. Their sum
 # includes each intent/result encoding AND original normal stdout bytes.
 role_bytes=(2048,768,768)
 combined=sum(role_bytes)+512
 if combined!=4096:raise ValueError('LOADER16_SOURCE_COMBINED_PROFILE')
 normal=((combined+4095)//4096+1)*4096
 if normal!=NORMAL_BYTES:raise ValueError('LOADER16_TWOFILE_PHYSICAL_PROFILE')
 return {'format':'aeris-loader16-funded-qualification-scope','version':1,'scope':SCOPE,
  'roles':list(funded_roles()),'normalCombinedLogicalAndEncodedBytes':combined,
  'normalPhysicalBytes':normal,'failurePhysicalBytes':FAILURE_BYTES,'finalPhysicalBytes':FINAL_BYTES,
  'futurePhysicalBytes':normal+FAILURE_BYTES+FINAL_BYTES,'diagnosticCapBytes':DIAGNOSTIC_CAP,
  'rawCaptureHardBytes':131072,'resultHardBytes':8192,'resultProfileBytes':4096,
  'freshReceiptBytes':0,'oldEvidenceCreditBytes':0,'failedOwnerRefundBytes':0,
  'globalMetadataScope':'UNCHANGED_FULL_21_ROLE_OWNER_CONTROL_PENDING_EMERGENCY_GUARDS',
  'nativeOrMissionExecutionFunded':False,'actorsAuthorized':False}

def initial_funding(allocated):
 if type(allocated)is not int or not 0<=allocated<=DIAGNOSTIC_CAP:raise ValueError('LOADER16_TYPED_ALLOCATION')
 profile=scope_profile();required=profile['futurePhysicalBytes']
 return {**profile,'actualBytes':allocated,'projectedBytes':allocated+required,
  'admitted':allocated+required<=DIAGNOSTIC_CAP}
