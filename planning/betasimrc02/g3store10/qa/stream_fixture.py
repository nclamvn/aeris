"""Unseen asynchronous typed byte corpus, not actual host/AP observations.

Request nonces and low clock bits vary on every power response. The schedule
keeps disk/power2Hz and inventory0.2Hz; it never groups offline rows by8.
"""
import hashlib,json,random,struct

def rows(seconds,*,seed=910031,base=910_000_000_000_000):
 rng=random.Random(seed);instance=rng.randbytes(16);sequence=0
 events=[]
 for i in range(int(seconds*2)+1):
  events.extend(((i*.5,1,i),(i*.5+.137,2,i)))
 for i in range(int(seconds//5)+1):events.append((i*5+.071,3,i))
 events.sort()
 for when,kind,i in events:
  sequence+=1;start=base+int(when*1e9)+rng.randrange(1_000_000);duration=rng.randrange(500_000,12_000_000);end=start+duration
  if kind==1:
   payload=struct.pack('<QQQddIQq',start,end,35*2**30-i*4096,8192.0+(i%7),34.5*2**30-i*4096,i+1,100_000_000+rng.randrange(1_000_000),rng.randrange(-1000,1000))
  elif kind==2:
   stdout=("Now drawing from 'AC Power'\n -InternalBattery-0 (id=1234567)\t100%; charged; 0:00 remaining present: true\n").encode()
   wait=duration-200_000;binding=struct.pack('<4sQQIIII16s16sQQQ',b'PB14',start-500_000,end+100_000,21001,21000,22000+i,i+1,instance,rng.randbytes(16),start+100_000,wait,wait//2)
   payload=struct.pack('<QQBBHH',start,end,1,100,len(stdout),0)+stdout+binding
  else:
   counters={'AVDPositiveGrowthBytes':i*4096,'additionalSelectedInputMetadataBytes':1884160,
    'allDeclaredStorageUniquePhysicalBytes':119607296+i*8192,'artifactBytes':30011392,
    'explicitRawExclusionCount':2,'exportBytes':i*32768,'externalReadOnlyInputAllocatedBytes':25812992,
    'historicalMetadataBytesDisclosedNotCurrentQuota':20549632,'historicalUniquePhysicalBytes':23273472,
    'metadataAccountingUpperBoundAtScan':42049536+i*4096,'metadataAccountingWriteSequenceAtScan':12+i*7,
    'metadataBytes':41897984+i*4096,'registeredRawAllocatedBytes':i*40960,
    'retainedHistoryExportLogicalBytes':2786816,'retainedHistoryRawAllocatedBytes':0,'taskAllocatedBytes':96333824+i*65536}
   payload=(json.dumps({'completedHostNs':end,'counters':counters,'failure':None,'startedHostNs':start},sort_keys=True,separators=(',',':'))+'\n').encode()
  if len(payload)>1024:raise AssertionError('fixture typed source bound')
  frame=struct.pack('<IBH',sequence,kind,len(payload))+payload
  yield int(when*1e9),kind,frame

def streamed_records(events,*,maximum_wait=250_000_000):
 """Independent deterministic async event oracle; actual writer tested separately."""
 pending=[];first=None
 for now,kind,frame in events:
  if pending and now-first>maximum_wait:
   yield first+maximum_wait,b''.join(pending);pending=[];first=None
  if not pending:first=now
  pending.append(frame)
  if len(pending)==8:
   yield now,b''.join(pending);pending=[];first=None
 if pending:yield first+maximum_wait,b''.join(pending)

def digest(events):
 h=hashlib.sha256();count=0
 for _,_,frame in events:h.update(frame);count+=1
 return count,h.hexdigest()
