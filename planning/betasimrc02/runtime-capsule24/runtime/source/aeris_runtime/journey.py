"""Cold same-case phase checkpoints. Never flight acceptance or authority.
Committed immutable byte prefixes only; resource case['phase'] is untouched.
"""
import hashlib,json,re,struct,time,zlib,math
from pathlib import Path
from .product_seal import original_rows
from .telemetry import CommittedTransportReader
from pilot.betaintegrated01.control01.mavlink import Framer
PHASES=('DISARMED_MISSION_PREPARATION','VIDEO_READY_BEFORE_ARM','AIRBORNE_CONTROL','PAYLOAD_SERVICE','REVIEW_RESTART','SAF_RECEIVED')
class DiagnosticPrefixError(ValueError):pass
class SourceIntegrityError(ValueError):pass
# Recognized original byte/context/safety contradictions remain hard failures.
# New parser coverage/snapshot incompleteness only yields diagnostic UNKNOWN.
_INTEGRITY={'AJZ_BLOCK_SHA','AJZ_BLOCK_PREVIOUS','AJZ_HEADER_CHAIN','AJZ_ROW_CLOCK_SEQUENCE','AJZ_SAME_JOURNAL','SOURCE_SESSION_CONTEXT','SOURCE_MISSION_JOIN','WORKSPACE_MISSION_SOURCE_JOIN','NO_SOURCE_ACTUATION_INTENT','AP_ALREADY_ARMED','NO_ARM_OR_MODE_COMMAND','TX_SOURCE','TX_TARGET','PREFIX_PRESENT','PREFIX_REGULAR','PROJECTION_REGULAR'}
def need(v,n):
 if not v:raise(SourceIntegrityError if n in _INTEGRITY else DiagnosticPrefixError)('JOURNEY_'+n)
def flight_prefixes(writer):
 # Observe a single data-lane cut, within the existing writer RPC200ms bound.
 # This waits only for a read observation, never repeats a command. Snapshot
 # lengths under mutex; all prefix reads/hashes happen AFTER lock release.
 from .product_writer import RPC_NS
 deadline=time.monotonic_ns()+RPC_NS
 acquired=writer.lock.acquire(timeout=max(0,(deadline-time.monotonic_ns())/1e9))
 if not acquired:
  if getattr(writer,'failure',None)is not None:raise writer.failure
  raise DiagnosticPrefixError('JOURNEY_WRITER_SNAPSHOT_DEADLINE')
 try:
  if getattr(writer,'failure',None)is not None:raise writer.failure
  if getattr(writer,'inflight',None)is not None:raise SourceIntegrityError('JOURNEY_WRITER_UNKNOWN_COMMIT')
  need(time.monotonic_ns()<=deadline,'WRITER_SNAPSHOT_DEADLINE')
  refs=[(n,dict(r))for n,r in writer.committed_files.items()if re.fullmatch(r'journal/flight-[a-f0-9-]{36}-s[0-9]{2}\.ajz01',n)]
  workspace=writer.committed_files.get('journal/workspace.jsonl');workspace=None if workspace is None else dict(workspace)
 finally:writer.lock.release()
 need(1<=len(refs)<=8 and sum(r['bytes']for _,r in refs)<=8*2**20,'FINITE_PREPARATION_FLIGHT_PREFIX');need(workspace is not None and type(workspace['bytes'])is int and 0<workspace['bytes']<=8*2**20,'COMMITTED_WORKSPACE_REQUIRED')
 out=[]
 for name,ref in sorted(refs)+[('journal/workspace.jsonl',workspace)]:
  path=writer.root/name;need(not path.is_symlink()and path.is_file(),'PREFIX_REGULAR')
  with path.open('rb')as f:raw=f.read(ref['bytes'])
  need(len(raw)==ref['bytes'],'PREFIX_PRESENT');out.append((name,ref,raw))
 _,workspace_ref,workspace_raw=out.pop();return out,(workspace_raw,workspace_ref)

def decode_open_prefixes(parts):
 """AJZ01 full committed blocks, including an intentionally OPEN final stream.
 No synthesized close/EOF or partial frame earns a preparation checkpoint.
 """
 sequence=0;previous='';journal=None;plain=[];last_ns=-1
 for ordinal,(_,_,raw)in enumerate(parts,1):
  need(raw.startswith(b'AJZ01\n')and len(raw)>=10,'AJZ_MAGIC');n=struct.unpack_from('!I',raw,6)[0];at=10+n;need(0<n<=2048 and at<=len(raw),'AJZ_HEADER_BOUND');h=json.loads(raw[10:at]);need(h.get('format')=='aeris-lossless-semantic-journal'and h.get('version')==1 and h.get('codec')=='AJZ01_DEFLATE_RAW_SYNC','AJZ_HEADER_IDENTITY');need(h.get('segment')==ordinal and h.get('firstSequence')==sequence+1 and h.get('previousRowSHA256')==previous,'AJZ_HEADER_CHAIN');journal=h['name']if journal is None else journal;need(journal==h['name'],'AJZ_SAME_JOURNAL');decoder=zlib.decompressobj(-15);block='0'*64;closed=False
  while at<len(raw):
   need(not closed and at+80<=len(raw),'AJZ_TORN_BLOCK');n,size,first,last=struct.unpack_from('!IIII',raw,at);need(n<=131072 and size<=65536 and at+80+n<=len(raw),'AJZ_BLOCK_BOUND_CHAIN');need(raw[at+16:at+48].hex()==block,'AJZ_BLOCK_PREVIOUS');body=raw[at:at+48+n];head=raw[at+48+n:at+80+n].hex();need(hashlib.sha256(body).hexdigest()==head,'AJZ_BLOCK_SHA');chunk=decoder.decompress(raw[at+48:at+48+n],size+1);need(len(chunk)==size and not decoder.unconsumed_tail and not decoder.unused_data,'AJZ_DECOMPRESSED_EXACT');closed=size==0
   if closed:need(first==last+1 and last==sequence and decoder.eof,'AJZ_CLOSE_RANGE')
   else:
    need(first==sequence+1 and chunk.endswith(b'\n'),'AJZ_ROW_RANGE')
    for line in chunk.splitlines():
     r=json.loads(line);need(type(r['n'])is int and r['n']==sequence+1 and r['previous']==previous and r['hostClockDomain']=='NODE_HRTIME_NS'and int(r['hostNs'])>=last_ns,'AJZ_ROW_CLOCK_SEQUENCE');sequence+=1;previous=r['sha256'];last_ns=int(r['hostNs'])
    need(sequence==last,'AJZ_ROW_COUNT');plain.append(chunk)
   need(sum(map(len,plain))<=8*2**20,'AJZ_LOGICAL8M');block=head;at+=80+n
  need(ordinal==len(parts)or closed,'AJZ_PRIOR_SEGMENT_MUST_CLOSE')
 need(plain,'AJZ_EMPTY');return original_rows(b''.join(plain),'sha256','previous','n',zero='')

def compare_readback(expected,actual,home):
 need(type(expected)is list and type(actual)is list and 1<=len(expected)==len(actual)<=64,'READBACK_COUNT')
 f32=lambda n:struct.unpack('<f',struct.pack('<f',n))[0]
 frame=lambda n:{6:3,5:0,11:10}.get(n,n)
 for i,(a,b)in enumerate(zip(expected,actual)):
  need(all(a[k]==b[k]for k in('seq','command','mission_type','autocontinue')),'READBACK_ITEM_IDENTITY')
  need(i==0 or a['command']in(178,206,2001,20)or frame(a['frame'])==frame(b['frame']),'READBACK_FRAME')
  for k in('param1','param2','param3','param4','z'):
   if i==0 and k=='z':continue
   need(type(a[k])in(int,float)and type(b[k])in(int,float)and math.isfinite(a[k])and math.isfinite(b[k]),'READBACK_FINITE')
   normalized=f32(math.trunc(f32(f32(a[k])*100))*f32(.01))if k=='z'and a['command']in(16,22)else a[k]
   need(abs(a[k]-b[k])<=.001 or abs(normalized-b[k])<1e-5,'READBACK_NUMERIC')
   if i and a['command']in(178,206)and k!='z':need(f32(a[k])==f32(b[k]),'CAMERA_SPEED_EXACT_F32')
  if i:need(all(type(b[k])is int and abs(a[k]-b[k])<=1 for k in('x','y')),'READBACK_COORDINATE')
 need(abs(home['lat']-10.854)<=1e-6 and abs(home['lon']-106.807)<=1e-6 and abs(home['amsl']-10)<=.5,'OBSERVED_HOME')
 need(abs(actual[0]['x']-round(home['lat']*1e7))<=1 and abs(actual[0]['y']-round(home['lon']*1e7))<=1 and abs(actual[0]['z']-home['amsl'])<=.02,'HOME_ITEM')

class PreparationOracle:
 def __init__(self,context):self.context=context;self.tx=Framer();self.rx=Framer();self.sent=[];self.download=[];self.armed=False;self.observed=False;self.heartbeat_clock=None;self.last_clock=-1;self.forward=Framer();self.intent=None;self.upload=[]
 def event(self,kind,data,ref):
  if kind=='FORWARD_INTENT':self.intent=(data['direction'],bytes.fromhex(data['rawHex']));return
  if kind in('FORWARD_LOCAL_RETURN','FORWARD_NOT_READY'):
   need(self.intent is not None,'ORIGINAL_FORWARD_INTENT');direction,raw=self.intent;self.intent=None
   if direction=='toAP':
    for f in self.forward.feed(raw[:data['sentBytes']],ref['observedHostNs']):
     if f['id']==73:self.upload.append(f['payload'].hex())
   return
  if kind not in('NATIVE_RX','AP_RELAY_RX'):return
  need(type(ref['observedHostNs'])is int and ref['observedHostNs']>=self.last_clock,'RAW_HOST_CLOCK');self.last_clock=ref['observedHostNs']
  framer=self.tx if kind=='NATIVE_RX'else self.rx
  for f in framer.feed(bytes.fromhex(data['rawHex']),ref['observedHostNs']):
   p=f['payload'];mid=f['id']
   if kind=='NATIVE_RX':
    need(f['system']==255 and f['component']==190,'TX_SOURCE');need(mid in(0,20,76,44,73,43,51,47),'UNKNOWN_OR_CONTROL_TX_IN_PREPARATION')
    if mid==76:
     cmd=struct.unpack_from('<H',p,28)[0];need(cmd not in(176,400),'NO_ARM_OR_MODE_COMMAND');need(cmd in(511,512),'UNKNOWN_PREPARATION_COMMAND');need(tuple(p[30:32])==(42,1),'TX_TARGET')
    need(mid not in(11,69,70),'NO_MODE_OR_MANUAL_MESSAGE')
    if mid==73:self.sent.append(p.hex())
   elif f['system']==42 and f['component']==1:
    if mid==0:self.observed=True;self.heartbeat_clock=ref['observedHostNs'];self.armed=bool(p[6]&128);need(not self.armed,'AP_ALREADY_ARMED')
    if mid==73:self.download.append(p.hex())
 def finish(self,expected,actual,*,cut_ns=None):
  cut_ns=time.monotonic_ns()if cut_ns is None else cut_ns
  need(type(cut_ns)is int and 0<=cut_ns<2**63,'ORIGINAL_CAPTURED_CUT_CLOCK')
  pending=self.tx.pending
  benign_heartbeat=bool(pending and((pending[0]==0xfd and len(pending)>=10 and int.from_bytes(pending[7:10],'little')==0)or(pending[0]==0xfe and len(pending)>=6 and pending[5]==0)))
  need(self.observed and not self.armed and(not pending or benign_heartbeat),'COMPLETE_DISARMED_CRC_PREFIX')
  need(self.heartbeat_clock is not None and 0<=cut_ns-self.heartbeat_clock<=1_500_000_000,'FRESH_CRC_UNARMED_WITNESS')
  need(len(self.upload)>=len(expected)and len(self.download)>=len(actual),'ACTUAL_UPLOAD_AND_DOWNLOAD_WIRE')
  def item(p):
   b=bytes.fromhex(p);params=struct.unpack_from('<ffffiifHHBBBBBB',b.ljust(38,b'\0'));return dict(zip(('param1','param2','param3','param4','x','y','z','seq','command','target_system','target_component','frame','current','autocontinue','mission_type'),params))
  # Readback is one exact sequence per item. Compare declared source readback
  # to CRC-verified original AP wire, not an ACK/UI ready Boolean.
  sent={item(p)['seq']:item(p)for p in self.upload}
  for a in expected:
   b=sent.get(a['seq']);need(b is not None and b['target_system']==42 and b['target_component']==1 and all(b[k]==a[k]for k in('command','x','y','frame','autocontinue','mission_type'))and all(b[k]==struct.unpack('<f',struct.pack('<f',a[k]))[0]for k in('z','param1','param2','param3','param4')),'RAW_AP_UPLOAD_JOIN')
  found={item(p)['seq']:item(p)for p in self.download}
  for a in actual:
   b=found.get(a['seq']);need(b is not None and b['target_system']==255 and b['target_component']==190 and b['mission_type']==0 and all(b[k]==a[k]for k in('command','x','y','frame','autocontinue','mission_type'))and all(b[k]==struct.unpack('<f',struct.pack('<f',a[k]))[0]for k in('z','param1','param2','param3','param4')),'RAW_AP_READBACK_JOIN')
  return {'CRCVerifiedTxMissionItems':len(self.upload),'CRCVerifiedReadbackItems':len(found),'APDisarmedObserved':True,'noArmOrModeOrManualIngress':True,'completeRelevantIngressPrefix':True,'trailingAPPartialBytesNotUsedAsEvidence':len(self.rx.pending),'physicalForwardingPartialBytesNotUsedAsEvidence':len(self.forward.pending)}

def preparation(owner,case,*,capture=None):
 started=time.monotonic_ns();cpu_started=time.thread_time_ns();capture={}if capture is None else capture
 parts,workspace=flight_prefixes(case['writer']);context=case['context'];workspace_raw,workspace_commit=workspace
 capture.update(sourceFlightPrefixes=[{'path':name,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'writeSequence':ref['writeSequence']}for name,ref,raw in parts],workspacePrefix={'path':'journal/workspace.jsonl','bytes':len(workspace_raw),'sha256':hashlib.sha256(workspace_raw).hexdigest(),'writeSequence':workspace_commit['writeSequence']})
 projection_path=case['root']/'raw/transport-state.json';need(not projection_path.is_symlink()and projection_path.is_file(),'PROJECTION_REGULAR')
 with projection_path.open('rb')as f:projection_raw=f.read(65537)
 cut_ns=time.monotonic_ns();need(len(projection_raw)<=65536,'PROJECTION_BOUND');projection=json.loads(projection_raw);capture.update(capturedRootHostNs=cut_ns,transportProjectionSHA256=hashlib.sha256(projection_raw).hexdigest(),transportProjectionBytes=len(projection_raw),transportProjectionOriginalBytesRetained=False,transportCommittedPrefix={'sequence':projection.get('rawJournalCommittedSequence'),'sha256':projection.get('rawJournalCommittedHead')})
 raw,rows,head=decode_open_prefixes(parts);short={k:context[k]for k in('run','epoch','boot','operator','generation')}
 sessions=[r for r in rows if r['kind']=='ROOT_WIRE_SESSION'];need(len(sessions)==1 and sessions[0]['data']['context']['context']==short,'SOURCE_SESSION_CONTEXT');backs=[r for r in rows if r['kind']=='READBACK_VERIFIED'];need(len(backs)==1,'ONE_ORIGINAL_READBACK');d=backs[0]['data'];compare_readback(d['expected'],d['actual'],d['home']);need(d['missionSha256']==sessions[0]['data']['missionSha256'],'SOURCE_MISSION_JOIN');need(not any(r['kind']=='TX_INTENT'and(r['data'].get('id')in(11,69,70)or r['data'].get('fields',{}).get('command')in(176,400))for r in rows),'NO_SOURCE_ACTUATION_INTENT')
 workspace_raw,workspace_commit=workspace;_,workspace_rows,workspace_head=original_rows(workspace_raw,'hash','previousHash','seq');bound=[r['data']for r in workspace_rows if r['kind']=='PRODUCT_MISSION_BOUND'];need(bound and bound[-1]['model']['binding']['missionSha256']==d['missionSha256']and bound[-1]['model']['binding']['planSha256']==sessions[0]['data']['planSha256'],'WORKSPACE_MISSION_SOURCE_JOIN')
 oracle=PreparationOracle(context);reader=CommittedTransportReader(case['root']/'raw/transport-journal',context,event_observer=oracle.event)
 while not reader.advance(projection):pass
 proof=oracle.finish(d['expected'],d['actual'],cut_ns=cut_ns)
 return {'candidateSHA256':owner.digest,'context':dict(context),'missionSHA256':d['missionSha256'],'workspacePrefix':{'path':'journal/workspace.jsonl','bytes':len(workspace_raw),'sha256':hashlib.sha256(workspace_raw).hexdigest(),'head':workspace_head,'writeSequence':workspace_commit['writeSequence']},'sourceFlightSHA256':hashlib.sha256(raw).hexdigest(),'sourceFlightHead':head,'sourceFlightPrefixes':[{'path':name,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'writeSequence':ref['writeSequence']}for name,ref,b in parts],'capturedRootHostNs':cut_ns,'cutMeaning':'NO_ARM_THROUGH_CAPTURED_COMMITTED_PREFIX_NOT_CURRENT_AUTHORITY','transportProjectionSHA256':hashlib.sha256(projection_raw).hexdigest(),'transportProjectionBytes':len(projection_raw),'transportProjectionOriginalBytesRetained':False,'transportCommittedPrefix':dict(reader.witness.prefix),'proof':proof,'coldValidationDiagnostic':{'startedRootHostNs':started,'finishedRootHostNs':time.monotonic_ns(),'threadCPUUsedNs':time.thread_time_ns()-cpu_started,'transportRows':reader.seq+1,'semanticRows':len(rows),'sourceStoredPrefixBytes':sum(len(b)for _,_,b in parts)},'flightAcceptance':False,'scope':'COLD_ORIGINAL_DISARMED_PREPARATION_NOT_FLIGHT_EXECUTION'}

def checkpoint(owner,case,name,observation=None):
 index=case.get('journeyIndex',0);need(index<len(PHASES)and name==PHASES[index],'PHASE_ORDER_OR_DUPLICATE');need(not case.get('admissionRevoked'),'REVOKED');proof={'scope':'SOURCE_CHECKPOINT_ONLY_ORIGINAL_FULL_GATE_STILL_REQUIRED','observation':observation};proof_status='PROGRESS_ONLY_NOT_ACCEPTANCE'
 if index==0:
  captured={}
  try:proof=preparation(owner,case,capture=captured);proof_status='COLD_PREFIX_INTERPRETED_NOT_LIVE_PERMISSION'
  except DiagnosticPrefixError as diagnostic:proof={'scope':'UNKNOWN_READONLY_DIAGNOSTIC_ORIGINAL_GUARDS_REMAIN_AUTHORITY','error':type(diagnostic).__name__+':'+str(diagnostic)[:512],'capturedOriginals':captured,'flightAcceptance':False,'noArmProven':False};proof_status='UNKNOWN_NOT_CHECKED_NO_ACCEPTANCE'
 capture=getattr(case.get('uiDriver'),'last_state_capture',None)
 if capture is not None:
  import base64
  try:
   need(capture.get('validated')is True and capture.get('responseComplete')is True and type(capture.get('raw'))is bytes and len(capture['raw'])<=131072,'COMPLETE_ORIGINAL_UI_STATE')
   packed=zlib.compress(capture['raw']);need(len(packed)<=16384,'PHASE_ORIGINAL_STATE_COMPRESSED16K')
   body={'format':'aeris-journey-original-ui-state','version':1,'candidateSHA256':owner.digest,'context':dict(case['context']),'encoding':'ZLIB_BASE64_EXACT_HTTP_RESPONSE','originalBytes':len(capture['raw']),'originalSHA256':hashlib.sha256(capture['raw']).hexdigest(),'startedHostNs':capture['startedNs'],'receivedHostNs':capture['receivedNs'],'originalResponse':base64.b64encode(packed).decode(),'acceptance':False}
  except(DiagnosticPrefixError,zlib.error)as diagnostic:
   raw=capture.get('raw');proof['originalUIStateRetention']={'status':'NOT_RETAINED_DIAGNOSTIC_ONLY','reason':str(diagnostic)[:128],'originalBytes':len(raw)if type(raw)is bytes else None,'originalSHA256':hashlib.sha256(raw).hexdigest()if type(raw)is bytes else None,'fullOriginalBytesRetained':False};body=None
  if body is not None:
   # Existing budget/writer/IO errors remain original operational failures.
   state_filename='journey-state-%02d.json'%(index+1);ref=owner.write(state_filename,body);proof['originalUIStateRef']={'path':'reports/'+state_filename,'bytes':ref['bytes'],'sha256':ref['sha256']}
 from .metadata_budget import encoded
 if len(encoded(proof))>4096:
  summary={k:proof[k]for k in('capturedRootHostNs','transportProjectionSHA256','transportCommittedPrefix','sourceFlightPrefixes','workspacePrefix')if k in proof}
  if 'capturedOriginals'in proof:summary.update({k:v for k,v in proof['capturedOriginals'].items()if k!='transportProjectionOriginal'})
  proof={'scope':'UNKNOWN_DIAGNOSTIC_PAYLOAD_NOT_RETAINED','diagnosticPayloadSHA256':hashlib.sha256(encoded(proof)).hexdigest(),'capturedOriginalSummary':summary,'fullOriginalBytesRetained':False,'flightAcceptance':False,'noArmProven':False};proof_status='UNKNOWN_NOT_CHECKED_NO_ACCEPTANCE'

 value={'format':'aeris-same-case-journey-checkpoint','version':1,'index':index+1,'name':name,'candidateSHA256':owner.digest,'context':dict(case['context']),'proof':proof,'proofStatus':proof_status,'stageMeaning':'ORIGINAL_UI_STEPS_REACHED_NOT_FLIGHT_PERMISSION','resourcePhase':case['phase'],'hostNs':time.monotonic_ns(),'flightAcceptance':False,'authorityGranted':False,'automaticRetry':False}
 metrics=getattr(owner,'check_metrics',None)
 if metrics is not None:
  snap=metrics.snapshot();value['checkStageDiagnosticCounters']={k:snap[k]for k in('totalStageObservations','stageNames','totalsCountWallCpuMaxWallMaxCpu','transportBeforeAfterCommittedHead','recordFailure','cpuMeaning')}
 ref=owner.event('JOURNEY_'+name,value);case['journeyIndex']=index+1;case['journeyName']=name;return ref
