"""QA synthetic clock journal. Schema mimics original receipts; not a live prime.
No actor, clock pipe, real15s prime, remote proof or runtime acceptance is claimed.
"""
from pathlib import Path
import hashlib,json,struct,zlib
from pilot.betaintegrated01.clock.correlation import Context,BoundedCorrelator
from aeris_runtime.admission import DISK_POLICY
from aeris_runtime.policy import clock_policy,clock_events
ZERO="0"*64
SHA=lambda b:hashlib.sha256(b).hexdigest()
def canonical(v):return json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def make(out,*,tamper_response=False,context=None):
 out=Path(out);root=out/"clock-journal";root.mkdir(parents=True)
 context={k:v for k,v in (context or {"run":"qa-original-clock","epoch":"a"*32,"boot":"b"*32}).items() if k in ("run","epoch","boot")};amendment="e"*64
 collected=[];clock=BoundedCorrelator(Context(**context),("127.0.0.1",9014),collected.append,max_pending=8,recent_limit=64)
 clock.register(1,10_000_000_000,Context(**context));clock.receive(struct.pack("<7Q",1,1_001_000_000,1_002_000_000,0,0,0,0),("127.0.0.1",9014),10_005_000_000,Context(**context))
 if tamper_response:collected[1]["offsetLowNs"]+=1
 head=ZERO;lines=[];rows=[]
 def row(kind,payload,frame=None):
  nonlocal head
  b={"v":2,"run":context["run"],"epoch":context["epoch"],"segment":0,"seq":len(rows),"previous":head,"kind":kind,"frame":frame,"payload":payload};raw=canonical(b);head=SHA(bytes.fromhex(head)+raw);v={"body":b,"crc32":format(zlib.crc32(raw),"08x"),"sha256":head};lines.append(canonical(v)+b"\n");rows.append(v);return v
 row("SEGMENT",{"ordinal":0,"startSequence":0,"previousSegmentSHA256":ZERO})
 row("EVENT",{"eventKind":"CLOCK_OWNER_BINDING","data":dict(context,originHostNs=9_000_000_000,sourceAmendmentSHA256=amendment,maximumEvents=clock_events(180),maximumRecordBytes=2048)})
 for d in collected:row("EVENT",{"eventKind":"CLOCK","data":d})
 response=rows[-1]
 d=dict(context,id=1,responseSequence=response["body"]["seq"],responseSHA256=response["sha256"],responseDurableHostNs=10_006_000_000,publicationBeginHostNs=10_007_000_000,hostReceiveNs=10_005_000_000,offsetLowNs=8_999_000_000,offsetHighNs=9_003_000_000)
 publication_row=row("EVENT",{"eventKind":"CLOCK_PUBLICATION","data":d})
 row("CLOSE",{"completedFrames":0,"scope":"RECORDING_ONLY_NOT_FLIGHT"})
 original=b"".join(lines);manifest={"format":"aeris-beta-journal-runtime02","version":2,"run":context["run"],"epoch":context["epoch"],"policy":clock_policy(180).__dict__,"scope":"HOST_RECORDING_FOUNDATION_NOT_AP_STAGE_OR_FLIGHT_ACCEPTANCE","diskGuardPolicy":DISK_POLICY,"diskGuardPriming":{"elapsedRealMonotonicNs":15_000_000_000,"historySpanNs":15_000_000_000,"primed":True,"source":"ACTUAL_HOST_15S_PRIME_NO_SYNTHETIC_SEED","sampleCount":151,"qaSyntheticSchemaFixture":True}}
 seal={"version":2,"run":context["run"],"epoch":context["epoch"],"segment":0,"startSequence":0,"endSequence":len(rows)-1,"fileBytes":len(original),"fileSHA256":SHA(original),"head":head,"previousSegmentSHA256":ZERO,"state":"SESSION_CLOSED"}
 session={"version":2,"run":context["run"],"epoch":context["epoch"],"segments":1,"records":len(rows),"head":head,"lastSegmentSHA256":SHA(original),"frames":0,"state":"COMPLETE_RECORDING","APExecutionAccepted":False}
 for name,v in (("manifest.json",manifest),("segment-000000.seal.json",seal),("session.json",session)):(root/name).write_bytes(canonical(v)+b"\n")
 (root/"segment-000000.jsonl").write_bytes(original)
 anchor={"version":1,"run":context["run"],"epoch":context["epoch"],"manifestSHA256":SHA((root/"manifest.json").read_bytes()),"sessionSHA256":SHA((root/"session.json").read_bytes()),"sealSHA256":[SHA((root/"segment-000000.seal.json").read_bytes())],"head":head}
 pub=dict(context,id=1,hostReceiveNs=d["hostReceiveNs"],offsetLowNs=d["offsetLowNs"],offsetHighNs=d["offsetHighNs"],uncertaintyNs=d["offsetHighNs"]-d["offsetLowNs"],clockResponseSequence=d["responseSequence"],clockResponseSHA256=d["responseSHA256"],clockPublicationSequence=publication_row["body"]["seq"],clockPublicationSHA256=publication_row["sha256"],publicationCompleteHostNs=10_008_000_000)
 return context,pub,{"expected_anchor":anchor,"source_amendment":amendment,"maximum_seconds":180,"observed_host_ns":10_010_000_000}
