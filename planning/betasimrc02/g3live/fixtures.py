"""Synthetic original-format G3 fixtures. Never Android/flight evidence."""
from pathlib import Path
from types import SimpleNamespace
import copy,hashlib,importlib.util,json,struct,zlib
from aeris_runtime.metadata_budget import encoded
from aeris_runtime.semantic_journal import MAGIC
ROOT=Path(__file__).resolve().parents[3]

def external(name,path):
 spec=importlib.util.spec_from_file_location(name,ROOT/path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
transport=external('qa_g3_transport_fixture','planning/betasimrc02/g3live/test_support/transport_fixture.py')
full=external('qa_g3_full_fixture','planning/betasimrc02/g3live/test_support/full_capture_fixture.py')
def sha(b):return hashlib.sha256(b).hexdigest()
def plain(v):return json.dumps(v,separators=(',',':'),ensure_ascii=False).encode()
def rows(data,*,semantic=False):
 out=[];head=''if semantic else'0'*64
 for n,(kind,body)in enumerate(data,1):
  q={'n':n,'previous':head,'kind':kind,'data':body,'hostClockDomain':'NODE_HRTIME_NS','hostNs':str(n*1000)}if semantic else{'seq':n,'previousHash':head,'kind':kind,'data':body}
  h=sha(plain(q));q['sha256'if semantic else'hash']=h;out.append(plain(q)+b'\n');head=h
 return b''.join(out),head

def ajz(path,name,data):
 raw,head=rows(data,semantic=True);header=plain({'format':'aeris-lossless-semantic-journal','version':1,'codec':'AJZ01_DEFLATE_RAW_SYNC','segment':1,'firstSequence':1,'previousRowSHA256':'','name':name})
 compress=zlib.compressobj(wbits=-15);one=compress.compress(raw)+compress.flush(zlib.Z_SYNC_FLUSH);last=compress.flush(zlib.Z_FINISH)
 blockhead='0'*64
 def block(chunk,length,first,end):
  nonlocal blockhead
  body=struct.pack('!IIII',len(chunk),length,first,end)+bytes.fromhex(blockhead)+chunk;blockhead=sha(body);return body+bytes.fromhex(blockhead)
 out=MAGIC+struct.pack('!I',len(header))+header+block(one,len(raw),1,len(data))+block(last,0,len(data)+1,len(data))
 path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(out)
 return {'segments':[{'file':str(path.parent.name+'/'+path.name),'storedBytes':len(out),'closed':True}],'head':head,'records':len(data),'durable':True}

def product(case,*,kind='LINK_LOSS',failure=None):
 root=case['root']/'product';journal=root/'journal';journal.mkdir(parents=True,exist_ok=True);c=case['context'];short={k:c[k]for k in('run','epoch','boot','operator','generation')};mission='9'*64
 failure=failure if failure is not None else(None if kind=='NATIVE_RESTART'else'ROOT_UNEXPECTED_EOF_NO_RECONNECT')
 flightdata=[('ROOT_WIRE_SESSION',{'context':{'context':short}})]
 if failure is not None:flightdata.append(('ROOT_WIRE_FIRST_FAILURE12',{'reason':failure}))
 flightdata.append(('LINK_CLOSE',{'failure':failure,'completion':{'complete':False}}))
 flight=ajz(journal/'flight-11111111-1111-4111-8111-111111111111-s01.ajz01','flight-fixture',flightdata)
 events=ajz(journal/'product-events-22222222-2222-4222-8222-222222222222-s01.ajz01','product-fixture',[
 ('FLIGHT_REVOKE_RECORDED',{'reason':'CLIENT_LOST'if kind=='NATIVE_RESTART'else'AP_CONTEXT_LOST','kind':'CLIENT_LOST'if kind=='NATIVE_RESTART'else'AP_CONTEXT_LOST','completed':True,'cleanup':'PRIVATE_PRIOR_INPUT_PAIR_THEN_HEARTBEAT_STOP'if kind=='NATIVE_RESTART'else'NO_OLD_CONTEXT_TX_ROOT_RECONCILIATION_REQUIRED','authorityRestorable':False}),('PRODUCT_HOST_CLOSE',{'authorityRestorable':False})])
 pre={'flightRun':c['run'],'flightBoot':c['boot'],'leaseCount':1,'leases':[{'payloadId':'rgb'}]};post={**pre,'leaseCount':0,'leases':[]}
 review={'format':'aeris-integrated-mission-review','version':1,'run':c['run'],'boot':c['boot'],'missionSHA256':mission,'accepted':False,'actualImages':0,'authorityRestorable':False,'flightClose':{'closed':True,'journal':flight,'failure':failure}}
 wal,walhead=rows([('PAYLOAD_LEASE_OBSERVED',{'flightRun':c['run'],'flightBoot':c['boot'],'payloadId':'rgb'}),('PAYLOAD_AUTHORITY_INVALIDATED',{'pre':pre,'post':post,'authorityRestored':False}),('BETA_FLIGHT_REVIEW',review)])
 (journal/'workspace.jsonl').write_bytes(wal)
 ownername='product-owner-'+('a'*16)+'.jsonl';(journal/ownername).write_bytes(plain({'sequence':1,'kind':'PROVIDER_CLOSED','body':{'proof':{'context':short,'authorityRevoked':True,'providerClosed':True,'durablyDrained':True,'missionSHA256':mission}}})+b'\n')
 seal={'format':'aeris-betasim-product-source-seal','version':1,'authorityRestorable':False,'product':{'closed':True,'context':short,'owner':{'phase':'CLOSED','owner':None,'missionSHA256':mission},'ownerJournal':'journal/'+ownername,'journal':events}}
 return seal,review

def raw(case,kind):
 root=case['root'];c=case['context'];rawroot=root/'raw';rawroot.mkdir(parents=True,exist_ok=True)
 # Full physical/correlator replay uses independent QA synthetic original bytes.
 q=full.make(rawroot,context={k:c[k]for k in('run','epoch','boot')})
 empty=sha(b'');pending={'toAPBytes':0,'toAPSHA256':empty,'toNativeBytes':0,'toNativeSHA256':empty}
 req={'run':c['run'],'epoch':c['epoch'],'boot':c['boot'],'action':'CUT_NATIVE_LINK','nonce':'7'*32,'hostNs':100}
 extra=[{'eventKind':'CUT_REQUEST','data':req},{'eventKind':'CUT_ACCEPTED','data':{'action':'CUT_NATIVE_LINK','nativeReconnectAllowed':False,'restoredAuthority':False,'pendingOutcome':'NOT_RETRIED_UNKNOWN_IF_PARTIAL','pending':pending}},{'eventKind':'CUT_CONNECTIONS_CLOSED','data':{'closeStartedHostNs':103,'closedHostNs':104,'nativeReconnectAllowed':False,'FDMClockUntouched':True,'applicationPassiveTXBytes':0}}]if kind=='LINK_LOSS'else[{'eventKind':'NATIVE_PATH_EOF','data':{'side':'native','noRetry':True,'pending':pending}},{'eventKind':'NATIVE_FAILURE_CONNECTIONS_CLOSED','data':{'closeStartedHostNs':102,'closedHostNs':103,'sourceSide':'native','socketFDsClosed':True,'pending':pending,'pendingOutcome':'NOT_RETRIED_UNKNOWN_IF_PARTIAL','nativeReconnectAllowed':False,'FDMClockUntouched':True,'applicationPassiveTXBytes':0,'restoredAuthority':False}}]
 events=[transport.passive('heartbeat',0,50,airborne=True),transport.passive('position',1,60,airborne=True),*extra]
 head='0'*64;items=[];prefix=None
 for n,event in enumerate(events):
  event=copy.deepcopy(event);event['data'].update(_boot=c['boot'],_observedHostNs=50 if n==0 else 60 if n==1 else 100+n)
  body={'v':2,'run':c['run'],'epoch':c['epoch'],'segment':0,'seq':n,'previous':head,'kind':'EVENT','frame':0,'payload':event};b=encoded(body).rstrip(b'\n');head=sha(bytes.fromhex(head)+b);items.append(encoded({'body':body,'crc32':format(zlib.crc32(b),'08x'),'sha256':head}))
  if n==1:prefix={'sequence':n,'sha256':head}
 directory=rawroot/'transport-journal';directory.mkdir();(directory/'segment-000000.jsonl').write_bytes(b''.join(items))
 projection={'run':c['run'],'epoch':c['epoch'],'boot':c['boot'],'rawPrefixMeaning':'APPEND_EVENT_RETURNED_AFTER_ORIGINAL_FSYNC','rawJournalCommittedSequence':len(items)-1,'rawJournalCommittedHead':head};(rawroot/'transport-state.json').write_bytes(encoded(projection))
 from aeris_runtime.telemetry import CommittedTransportReader
 r=CommittedTransportReader(directory,c);r.advance({**projection,'rawJournalCommittedSequence':prefix['sequence'],'rawJournalCommittedHead':prefix['sha256']})
 airborne={'heartbeat':r.witness.h,'position':r.witness.p,'committedPrefix':prefix}
 return q,airborne
