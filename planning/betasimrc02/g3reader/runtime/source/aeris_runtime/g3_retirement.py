"""Intentional context retirement handshake. No flight completion or clock waiver.

Backend validates Root time in the same host clock. Linux AP consumes a bounded
local retirement phase and the exact fsynced backend acknowledgement; it never
subtracts a host monotonic timestamp from a guest monotonic timestamp.
"""
from pathlib import Path
import hashlib,json,re
from .metadata_budget import encoded
KINDS={'LINK_LOSS','AP_REBOOT','NATIVE_RESTART','AP_OBSERVATION'}
def need(v,n):
 if not v:raise ValueError('G3_RETIREMENT_'+n)
def decode(raw):
 def unique(xs):
  d={}
  for k,v in xs:need(k not in d,'DUPLICATE_KEY');d[k]=v
  return d
 return json.loads(raw,object_pairs_hook=unique)
def control_path(config,name='g3-retirement-request.json'):
 from .paths import repository
 from .integrated_release import roles
 need(name in('g3-retirement-request.json','g3-cut-request.json'),'CONTROL_ALLOWLIST')
 matches=[r for r in roles().values()if r['run']==config['run']]
 need(len(matches)==1 and matches[0]['kind']in('link-loss','ap-reboot','native-restart','ap-observation'),'SOURCE_HELD_CONTROL_ROLE')
 expected='evidence/betarc01/'+matches[0]['slot']+'/sessions/'+config['run']+'/product/reports/'+name
 need(config['g3ControlRelativeRoot']==expected.rsplit('/',1)[0],'EXACT_METADATA_CONTROL_ROOT')
 return repository()/expected
def read_request(path,config,*,host_now=None):
 p=Path(path);need(p.is_file()and not any(x.is_symlink()for x in[p,*p.parents])and p.stat().st_size<=4096,'ORIGINAL_REQUEST_FILE')
 raw=p.read_bytes();v=decode(raw)
 need(set(v)=={'format','version','kind','run','epoch','boot','candidateSHA256','nonce','requestedHostNs','purpose'},'EXACT_SCHEMA')
 need(v['format']=='aeris-g3-context-retirement-request'and type(v['version'])is int and v['version']==1 and v['kind']in KINDS,'SCHEMA')
 need(all(v[k]==config[k]for k in('run','epoch','boot'))and v['candidateSHA256']==config['runtimeCandidateSHA256'],'CONTEXT_SOURCE')
 need(re.fullmatch('[a-f0-9]{32}',v['nonce'])and type(v['requestedHostNs'])is int and v['requestedHostNs']>=0,'NONCE_CLOCK')
 need(v['purpose']==('REBOOT_AFTER_CAPTURE'if v['kind']=='AP_REBOOT'else'CLOSE_READONLY_CONTEXT'if v['kind']=='AP_OBSERVATION'else'CLOSE_INTERRUPTED_CONTEXT'),'EXPLICIT_PURPOSE')
 if v['kind']=='AP_OBSERVATION':need(type(config.get('readOnlyBootProbeRC01'))is dict,'READONLY_SOURCE_SCOPE')
 need(encoded(v)==raw,'CANONICAL_ORIGINAL')
 if host_now is not None:need(type(host_now)is int and 0<=host_now-v['requestedHostNs']<=2_000_000_000,'HOST_FRESH2S')
 return v,hashlib.sha256(raw).hexdigest()
def acknowledgement(request,request_sha,observed_ns,finished_ns,*,frames,pending,clock_anchor,journal_anchor,clock_publication):
 need(all(type(x)is int for x in(observed_ns,finished_ns,frames))and 0<=request['requestedHostNs']<=observed_ns<=finished_ns,'HOST_CHRONOLOGY')
 need(observed_ns-request['requestedHostNs']<=2_000_000_000 and finished_ns-observed_ns<=2_000_000_000,'RETIREMENT_ACK2S')
 need(frames>0 and pending is not None and pending.get('admittedFrames')==frames and pending.get('modelStepComputed')is False and pending.get('sensorSent')is False,'EXACT_NEXT_UNADMITTED_SERVO')
 need(type(clock_anchor)is dict and type(journal_anchor)is dict and type(clock_publication)is dict,'ORIGINAL_DURABLE_ANCHORS')
 return {'format':'aeris-g3-backend-retirement-ack','version':1,'request':request,'requestSHA256':request_sha,'observedHostNs':observed_ns,'finishedHostNs':finished_ns,'completedFrames':frames,'pendingUnadmitted':pending,'clockAnchor':clock_anchor,'journalAnchor':journal_anchor,'clockPublication':clock_publication,'normalMissionAccepted':False,'authorityRestorable':False}
def verify_ack(path,config,*,request_path,observed_guest_ns,now_guest_ns):
 p=Path(path);need(p.is_file()and not p.is_symlink()and p.stat().st_size<=262144,'ORIGINAL_BACKEND_RESULT')
 result=decode(p.read_bytes());request,h=read_request(request_path,config)
 need(result.get('status')=='HOST_CAPTURE_CLOSED_NOT_FLIGHT_ACCEPTANCE'and all(result.get(k)==config[k]for k in('run','epoch','boot')),'ORIGINAL_NORMAL_CAPTURE_ONLY')
 a=result.get('g3RetirementAck');need(type(a)is dict and a.get('format')=='aeris-g3-backend-retirement-ack'and a.get('version')==1,'ACK_REQUIRED')
 expected=acknowledgement(request,h,a['observedHostNs'],a['finishedHostNs'],frames=a['completedFrames'],pending=a['pendingUnadmitted'],clock_anchor=a['clockAnchor'],journal_anchor=a['journalAnchor'],clock_publication=a['clockPublication'])
 need(a==expected and a['clockAnchor']==result['clockCommitAnchor'],'EXACT_ACK_SOURCE_JOIN')
 need(type(observed_guest_ns)is int and type(now_guest_ns)is int and 0<=now_guest_ns-observed_guest_ns<=2_000_000_000,'GUEST_LOCAL_RETIREMENT2S')
 need(result.get('frames')==a['completedFrames']and result.get('pendingUnadmittedRetained')is True,'FRAME_ACCOUNTING')
 from .g3_clock import validate_publication_clock
 validate_publication_clock(config,request,a['clockPublication'],a['finishedHostNs'],now_guest_ns)
 return a
