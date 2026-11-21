"""Pure bounded audit receipt decoder, shared without importing an old engine."""
from pathlib import Path
import base64,hashlib,json,re
HEX=re.compile('[a-f0-9]{64}')
RECEIPT_MAX=4096
EXPECTED_POLICY='967a9b88ccd9feb915ae20a6e1ec8082e6dadd9df78664127b5978d6c04bea51'
EXPECTED_GATE='37ad0576cb039478939ec00397e3d1ea4f6454570e49a0e97ec4d24393eab0dc'
EXPECTED_CHECKER='f154d6923b0f3435e0c95c7b9f61fba13e05ba123a6ce39adec44da0bed6fb49'
EXPECTED_ARCHIVE_BASELINES='c43bbafdd65b893eb394c0d66ef9c757bb19cf5ed8fa7f64bd5036291e48cb11'
KNOWN_GAP='research/gcs34/__pycache__/capture.cpython-314.pyc'
def need(v,n):
 if not v:raise ValueError('RUNTIME_AUDIT_'+n)
def canonical(v):return(json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def decode_receipt(raw):
 need(type(raw)is bytes and 0<len(raw)<=RECEIPT_MAX,'RECEIPT4K')
 value=json.loads(raw);need(canonical(value)==raw,'RECEIPT_CANONICAL')
 need(value.get('format')=='aeris-offline-historical-audit-receipt'and type(value.get('version'))is int and value['version']==1,'RECEIPT_FORMAT')
 need(value.get('scope')=='AS_OF_AUDIT'and value.get('actorsAuthorized')is False and value.get('currentArchiveIntegrityClaim')is False and value.get('currentCandidateQualification')=='NOT_CHECKED','AS_OF_NOT_CURRENT_AUTHORITY')
 need(value.get('archiveBaselineSHA256')==EXPECTED_ARCHIVE_BASELINES,'ARCHIVE_BASELINE_IDENTITY')
 need(value.get('policySHA256')==EXPECTED_POLICY and value.get('gateSourceSHA256')==EXPECTED_GATE,'TRUSTED_OFFLINE_POLICY_AND_TOOL')
 status=value.get('historicalCompleteness');need(status=='INCOMPLETE_KNOWN_GAP','AUDIT_COMPLETENESS_STATUS')
 original=value.get('original');need(type(original)is dict and set(original)=={'stdout','stderr','exit','startedHostNs','finishedHostNs','checkerSHA256'},'ORIGINAL_CAPTURE_SCHEMA')
 need(type(original['exit'])is int and original['exit']==0 and all(type(original[k])is int and 0<original[k]<2**64 for k in('startedHostNs','finishedHostNs'))and original['startedHostNs']<=original['finishedHostNs']and type(original['checkerSHA256'])is str and original['checkerSHA256']==EXPECTED_CHECKER,'ORIGINAL_CAPTURE_TYPES')
 streams={}
 for label in('stdout','stderr'):
  row=original[label];need(type(row)is dict and set(row)=={'base64','bytes','sha256'},'ORIGINAL_STREAM_SCHEMA')
  need(type(row['bytes'])is int and 0<=row['bytes']<=131072 and type(row['sha256'])is str and HEX.fullmatch(row['sha256']),'ORIGINAL_STREAM_TYPES')
  body=base64.b64decode(row['base64'],validate=True);need(len(body)==row['bytes']and sha(body)==row['sha256'],'ORIGINAL_STREAM_ROUNDTRIP');streams[label]=body
 need(sum(map(len,streams.values()))<=131072 and not streams['stderr'],'ORIGINAL_COMPLETE_PROFILE')
 report=json.loads(streams['stdout']);need(type(report)is dict and set(report)=={'AndroidStarted', 'candidateIssues', 'protectedPaths', 'candidateReferences', 'status', 'contentMatched', 'different', 'manifestErrors', 'candidateWrites', 'format', 'missing', 'protectedTargetWrites', 'contentMatchedThroughExistingSymlink', 'wrongLinkTargets', 'explicitLinkTargets', 'candidateManifests', 'unexpectedDifferent', 'ENDUREHistoryRewritten', 'candidateScope', 'continuousPathPresenceClaim'},'ORIGINAL_EXACT_REPORT_SCHEMA');need(report.get('format')=='aeris-betasimrc01-historical-readonly-recheck'and report.get('protectedTargetWrites')is False and report.get('candidateWrites')is False and report.get('ENDUREHistoryRewritten')is False and report.get('AndroidStarted')is False,'ORIGINAL_READONLY_REPORT')
 need(all(report.get(k)==[]for k in('unexpectedDifferent','wrongLinkTargets','manifestErrors','candidateIssues')),'ORIGINAL_UNKNOWN_HISTORY_FAILURE')
 for key in('protectedPaths','contentMatched','contentMatchedThroughExistingSymlink','explicitLinkTargets','candidateManifests','candidateReferences'):need(type(report[key])is int and report[key]>=0,'ORIGINAL_TYPED_COUNT:'+key)
 need(report['protectedPaths']==68626 and report['contentMatched']+len(report['missing'])+len(report['different'])==report['protectedPaths'],'ORIGINAL_COUNT_CONSERVATION')
 need(report['explicitLinkTargets']==82 and report['contentMatchedThroughExistingSymlink']==30,'ORIGINAL_LINK_COUNTS')
 need(report['candidateManifests']>=50 and report['candidateReferences']>=9875 and report['candidateScope']=='EXACT_ELEVEN_CUMULATIVE_GUARDED_POOLS_PLUS_CONTENT_OBJECTS','ORIGINAL_CANDIDATE_SCOPE')
 need(report['continuousPathPresenceClaim']is False,'NO_CONTINUOUS_PATH_PRESENCE_CLAIM')
 need(report.get('different')==[{'actualSHA256': '9ae9e59748c90dae615a80e3365dbdf6d6279649b4d39067d3f85236de47fe37', 'expectedSHA256': '80266a84eda2b6c650e2b895f448af8ee5c328b40a95c86a3a9fd80e543c6670', 'path': 'README.md'}, {'actualSHA256': '8c8fd4ea3ec2fef3422ff00c49fcdcfc03ee6987c8cf7b04a014082ea4321585', 'expectedSHA256': '50d035727878438b59d9bb6d864cc2d5476d2af01d621529ef60e55d2cc1310f', 'path': 'docs/ROADMAP.md'}],'ORIGINAL_ALLOWED_DIFFERENCES_ONLY')
 gap=report.get('missing');need((status=='INCOMPLETE_KNOWN_GAP'and gap==[KNOWN_GAP]and report.get('status')=='FAIL')or(status=='COMPLETE_AS_OF_AUDIT'and gap==[]and report.get('status')=='PASS'),'KNOWN_GAP_NOT_FALSE_COMPLETE')
 need(value.get('knownHistoricalGap')==(KNOWN_GAP if gap else None),'GAP_DISCLOSURE')
 return value
