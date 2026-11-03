"""Read-only G106 original IPC diagnosis. No runtime, qualification or retry."""
from pathlib import Path
import hashlib,json,sys

ROOT=Path(__file__).resolve().parents[4]
CANDIDATE='7dedae72939ba8b573d2fc56dfe4bd9786dada70a8d3a5467690397121aa491d'
SOURCE=ROOT/'evidence/nativejournal17/candidates'/CANDIDATE/'source'
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(SOURCE))
from aeris_runtime.ipc_trace10 import decode
from aeris_runtime.host_health import HEADER,POWER_ROW,DISK_ROW
from aeris_runtime.power_worker import BINDING
from aeris_runtime.product_trace15 import decode as decode_writer
from aeris_runtime.darwin_disk11 import decode as decode_disk

refs={}
def raw(path):
 p=ROOT/path;b=p.read_bytes();refs[path]={'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()};return b
def obj(path):return json.loads(raw(path))
def need(v,reason):
 if not v:raise ValueError(reason)
def summary(slot):
 base='evidence/betarc01/'+slot
 outer=obj('evidence/betarc01/ROOT-LAUNCH-'+slot.upper()+'.json')
 launch=obj(base+'/guardian/launch.json')
 closure=obj(base+'/guardian/closure.json')
 client=decode(raw(base+'/reports/hosthealth-ipc-client.bin'),expected_candidate=CANDIDATE,expected_binding=launch['healthBinding'])
 server=decode(raw(base+'/guardian/hosthealth-ipc-server.bin'),expected_candidate=CANDIDATE,expected_binding=launch['healthBinding'])
 ch,sh=client['header'],server['header']
 need(ch['pid']==outer['pid'] and sh['pid']==launch['guardianPID'],'EXTERNAL_LAUNCH_PID_JOIN')
 need(ch['endpoint']==sh['endpoint'] and ch['endpointIdentity']==sh['endpointIdentity'],'CROSS_RAW_ENDPOINT_IDENTITY_JOIN')
 # The historical endpoint inode is joined between originals, not re-observed live.
 sr=refs[base+'/guardian/hosthealth-ipc-server.bin']
 need(all(sr[k]==closure['ipcTraceRef'][k]for k in('bytes','sha256')),'CLOSURE_ORIGINAL_TRACE_REF')
 for h,role in((ch,'client'),(sh,'server')):need(h['role']==role and h['recorderFailure'] is None,'ROLE_AND_RECORDER')
 for row in client['rows']:
  q=row['requestParsed'];need(q=={'challenge':row['metadata']['n'],'instance':launch['healthBinding']['instance']},'EXACT_ORIGINAL_CHALLENGE_REQUEST')
  need(row['metadata']['p']==launch['guardianPID'],'CLIENT_PEER_PID')
 return {'slot':slot,'ownerPID':ch['pid'],'guardianPID':sh['pid'],'candidate':CANDIDATE,
  'outerReturncode':outer['returncode'],'clientTotal':ch['total'],'serverTotal':sh['total'],
  'clientFirstFailedSequence':ch['firstFailedSequence'],
  'retainedClientRows':len(client['rows']),'retainedServerRows':len(server['rows']),
  'retainedAcceptedClientExchangeMs':[round(r['elapsedNs']/1e6,6)for r in client['rows']if r['flags']['accepted']],
  'wholeRunMaxLatencyKnown':False,'endpointHistoricalCrossRawJoinedNotLiveInodeReobservation':True},client,server

def analyze():
 runs={};decoded={}
 for slot in('m901','m902','g106'):
  r,c,s=summary(slot);runs[slot]=r;decoded[slot]=(c,s)
 c,s=decoded['g106'];f=c['rows'][-1];matches=[r for r in s['rows']if r['metadata']['n']==f['metadata']['n']and r['requestOriginal']==f['requestOriginal']]
 need(len(matches)==1,'UNIQUE_RAW_NONCE_REQUEST_JOIN');v=matches[0];b=f['times']['begin']
 need(f['flags']['timeout']and f['responseOriginal']==b'' and not f['flags']['accepted'],'ORIGINAL_CLIENT_TIMEOUT_ZERO_RESPONSE')
 need(v['flags']['send_partial_unknown']and v['responseParsed']is not None,'ORIGINAL_INTENDED_SERVER_RESPONSE_NOT_DELIVERY')
 offset=lambda ts:{k:round((n-b)/1e6,6)for k,n in ts.items()if n is not None}
 phase=obj('evidence/betarc01/g106/guardian/phase-timing.json')
 near=[]
 for name,t in phase['hostHealthTraces'].items():
  if not isinstance(t,dict)or 'rows'not in t:continue
  for r in t['rows']:
   if r[3]<b+1_000_000_000 and r[3]+r[4]>b-1_000_000_000:
    near.append({'trace':name,'sequence':r[0],'code':t['codes'][r[1]],'threadID':r[2],
     'startOffsetMs':round((r[3]-b)/1e6,6),'wallMs':r[4]/1e6,'threadCPUMs':r[5]/1e6,'failed':r[6]})
 audit=raw('evidence/betarc01/g106/guardian/health-audit.bin');at=0;powers=[];disk=[]
 while at<len(audit):
  seq,kind,n=HEADER.unpack_from(audit,at);at+=HEADER.size;r=audit[at:at+n];at+=n;need(len(r)==n,'AUDIT_PARTIAL_ROW')
  if kind==2:
   qs,qe,ac,battery,on,en=POWER_ROW.unpack_from(r);bind=BINDING.unpack_from(r,POWER_ROW.size+on+en)
   if qs<=b+1e9 and qe>=b-1e9:
    magic,request,received,pid,parent,command,num,instance,nonce,ps,pw,pc=bind
    need(magic==b'PB14'and parent==s['header']['pid']and request<=qs<=ps<=ps+pw<=qe<=received,'POWER_ORIGINAL_CLOCK_BINDING')
    powers.append({'auditSequence':seq,'querySequence':num,'helperPID':pid,'commandPID':command,'AC':bool(ac),'battery':battery,
     'requestOffsetMs':(request-b)/1e6,'queryStartOffsetMs':(qs-b)/1e6,'queryEndOffsetMs':(qe-b)/1e6,
     'receivedOffsetMs':(received-b)/1e6,'popenStartOffsetMs':(ps-b)/1e6,'popenWallMs':pw/1e6,'popenThreadCPUMs':pc/1e6})
  elif kind==1:
   d=DISK_ROW.unpack(r)
   if abs(d[0]-b)<=1e9:disk.append({'auditSequence':seq,'startOffsetMs':(d[0]-b)/1e6,'completedOffsetMs':(d[1]-b)/1e6,'checks':d[5],'maximumObservedGapMs':d[6]/1e6})
 need(at==len(audit),'AUDIT_COMPLETE_ROWS')
 terminal=obj('evidence/betarc01/g106/reports/owner-terminal.json')
 writer=decode_writer(raw('evidence/betarc01/g106/reports/product-writer-stage15.bin'),candidate=CANDIDATE,pid=runs['g106']['ownerPID'])
 hostdisk=decode_disk(raw('evidence/betarc01/g106/reports/host-disk-attribution.bin'),candidate=CANDIDATE)
 for name in('host_health.py','power_worker.py','ipc_trace10.py','stage_trace.py'):raw(str((SOURCE/'aeris_runtime'/name).relative_to(ROOT)))
 for suffix in('stdout','stderr'):raw('evidence/betarc01/ROOT-LAUNCH-G106.'+suffix+'.txt')
 reply=v['responseParsed']
 return {'format':'aeris-h12-g106-readonly-diagnosis','version':1,'candidate':CANDIDATE,
  'scope':'ORIGINAL_BYTE_REPLAY_DIAGNOSTIC_NOT_ACCEPTANCE_NOT_RETRY_AUTHORITY',
  'runs':runs,'failure':{'clientSequence':f['metadata']['s'],'serverSequence':v['metadata']['s'],
   'challenge':f['metadata']['n'],'requestBytes':len(f['requestOriginal']),'responseBytesReceived':0,
   'responseBytesIntended':len(v['responseOriginal']),'clientClockOffsetsMs':offset(f['times']),
   'serverClockOffsetsMs':offset(v['times']),'serverPostParseToSendMs':(v['times']['send_begin']-v['times']['parse_end'])/1e6,
   'replyClockOffsetMs':(reply['responseHostNs']-b)/1e6,'intendedReplyNotReceived':True,
   'inventoryInFlight':reply['inventoryInFlightStartNs'],'pendingAuditRows':reply['audit']['pendingRows'],
   'snapshotFailure':reply['failure'],'clientErrorPrefix':f['metadata']['e'],'serverErrorPrefix':v['metadata']['e']},
  'nearbyOriginalAuxiliaryTimings':near,'nearbyOriginalPowerAudit':powers,'nearbyOriginalDiskAudit':disk,
  'writerTrace':{'total':writer['header']['total'],'retainedRows':len(writer['rows']),'coverage':writer['header']['coverage'],'notEvidenceOfFilesystemAbsence':True},
  'hostDiskAttribution':{'coverage':hostdisk['header']['coverage'],'causalProcess':hostdisk['causalProcess'],
    'overlappingSampleCosts':[{'sequence':r['sequence'],'beginOffsetMs':(r['begin']-b)/1e6,'endOffsetMs':(r['end']-b)/1e6,'threadCPUMs':r['threadCPU']/1e6,'swap':r['swap']}for r in hostdisk['rows']if r['begin']<b+1e9 and r['end']>b-1e9]},
  'terminal':{'status':terminal['status'],'APStarted':terminal['APStarted'],'normalCompletedClosureClaimed':terminal['normalCompletedClosureClaimed'],'secondaryErrors':terminal['secondaryErrors']},
  'classification':{'proven':'HEALTH_REPLY_MISSED_100MS_DEADLINE_BEFORE_ANDROID_READY',
   'directFilesystemServingCall':False,'overlappingInventoryScan':False,
   'hostSchedulingOrWaitHypothesis':'SUPPORTED_BY_CROSS_PROCESS_LOW_CPU_WALL_DELAYS_NOT_PROVEN_CAUSE',
   'exactServer67msStage':'UNKNOWN_CHECK_SNAPSHOT_LOCK_OR_SCHEDULING_UNINSTRUMENTED',
   'retryJustified':False,'guardChangeJustified':False},'rawOriginals':refs}

if __name__=='__main__':print(json.dumps(analyze(),sort_keys=True,indent=2))
