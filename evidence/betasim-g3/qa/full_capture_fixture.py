"""QA synthetic one-frame full-layer fixture. No AP/Android/real15sprime.
Actual Model/FDM09/APStage09/cold clock verifiers are used on authored bytes.
"""
from pathlib import Path
import base64,hashlib,importlib.util,json,struct
from aeris_runtime.foundation.fdm09 import compact_line,logical,CODEC
from aeris_runtime.foundation.ap_stage09 import StageDrainer,EVENT
from aeris_runtime.admission import DISK_POLICY
from aeris_runtime.policy import main_policy
from pilot.betaintegrated01.runtime.physics_reference import Model,profile
ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location("qa_clock_fixture_for_full_capture",Path(__file__).with_name("clock_original_fixture.py"))
clockfixture=importlib.util.module_from_spec(spec);spec.loader.exec_module(clockfixture)
ZERO="0"*64
SHA=lambda x:hashlib.sha256(x).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def make(out,*,context=None):
 out=Path(out);context,pub,clockopts=clockfixture.make(out,context=context)
 run,epoch,boot=[context[k]for k in("run","epoch","boot")];root=out/"journal";root.mkdir()
 raw=struct.pack("<HHI16H",18458,1200,0,*([800]*16));pendingraw=struct.pack("<HHI16H",18458,1200,1,*([800]*16))
 sensor=("\n"+json.dumps(Model(profile("empty","calm",32)).step([800]*16,1/1200),separators=(",",":"),allow_nan=False)+"\n").encode()
 origin=9_000_000_000
 fields={"clockAdmissionScopeVersion":9,"originalReceiveKind":1,"clockAtOriginalReceiptStatus":0,"originalReceiveSinceOriginNs":1_020_000_000,"receiveSinceOriginNs":1_020_000_000,"clockAdmissionSinceOriginNs":1_020_000_000,"clockCheckAtAdmissionSinceOriginNs":1_020_000_000,"clockPublicationAtAdmission":pub["clockPublicationSequence"],"clockPublicationCompleteAtAdmissionSinceOriginNs":1_008_000_000,"clockIDAtAdmission":1,"clockAgeAtAdmissionNs":15_000_000,"computeBeginSinceOriginNs":1_021_000_000,"computeEndSinceOriginNs":1_022_000_000,"clockCheckBeforeSendSinceOriginNs":1_023_000_000,"clockPublicationAtSend":pub["clockPublicationSequence"],"clockPublicationCompleteAtSendSinceOriginNs":1_008_000_000,"clockIDBeforeSend":1,"clockAgeBeforeSendNs":18_000_000,"sendBeginSinceOriginNs":1_024_000_000,"clockAtomicPermitSinceOriginNs":1_023_500_000,"clockAtomicPermitAgeNs":18_500_000,"sendEndSinceOriginNs":1_025_000_000,"frameGroupEndSinceOriginNs":1_026_000_000,"unadmittedClockWaitNs":0,"wireFrame":0,"rateHz":1200,"sensorBytes":len(sensor)}
 bodies=[];physical=[];head=ZERO;state={}
 def add(kind,payload,frame=None):
  nonlocal head
  b={"v":2,"run":run,"epoch":epoch,"segment":0,"seq":len(bodies),"previous":head,"kind":kind,"frame":frame,"payload":payload};original=logical(b);head=json.loads(original)["sha256"];physical.append(compact_line(b,original,stage_state=state));bodies.append(b)
 add("SEGMENT",{"ordinal":0,"startSequence":0,"previousSegmentSHA256":ZERO})
 add("EVENT",{"eventKind":"TIMING_ORIGIN","data":{"hostMonotonicNs":origin}})
 add("RX",{"base64":base64.b64encode(raw).decode()},0)
 add("INTENT",{"base64":base64.b64encode(sensor).decode()},0)
 add("SENT",{"returnedBytes":len(sensor),"expectedBytes":len(sensor),"scope":"LOCAL_CALLBACK_RETURN_NOT_AP_EXECUTION"},0)
 add("EVENT",{"eventKind":"STAGE","data":{"frame":0,"fields":fields}})
 add("EVENT",{"eventKind":"BACKEND_STOP","data":{"frames":1,"pendingRetained":True}})
 add("CLOSE",{"completedFrames":1,"scope":"RECORDING_ONLY_NOT_FLIGHT"})
 stored=b"".join(physical)
 manifest={"format":"aeris-beta-journal-runtime02","version":2,"run":run,"epoch":epoch,"policy":main_policy(180).__dict__,"scope":"HOST_RECORDING_FOUNDATION_NOT_AP_STAGE_OR_FLIGHT_ACCEPTANCE","diskGuardPolicy":DISK_POLICY,"diskGuardPriming":{"elapsedRealMonotonicNs":15_000_000_000,"historySpanNs":15_000_000_000,"primed":True,"source":"ACTUAL_HOST_15S_PRIME_NO_SYNTHETIC_SEED","sampleCount":151,"qaSyntheticSchemaFixture":True},"physicalCodec":CODEC}
 seal={"version":2,"run":run,"epoch":epoch,"segment":0,"startSequence":0,"endSequence":len(bodies)-1,"fileBytes":len(stored),"fileSHA256":SHA(stored),"head":head,"previousSegmentSHA256":ZERO,"state":"SESSION_CLOSED"}
 session={"version":2,"run":run,"epoch":epoch,"segments":1,"records":len(bodies),"head":head,"lastSegmentSHA256":SHA(stored),"frames":1,"state":"COMPLETE_RECORDING","APExecutionAccepted":False}
 for name,v in (("manifest.json",manifest),("segment-000000.seal.json",seal),("session.json",session)):(root/name).write_bytes(canon(v)+b"\n")
 (root/"segment-000000.jsonl").write_bytes(stored)
 anchor={"version":1,"run":run,"epoch":epoch,"manifestSHA256":SHA((root/"manifest.json").read_bytes()),"sessionSHA256":SHA((root/"session.json").read_bytes()),"sealSHA256":[SHA((root/"segment-000000.seal.json").read_bytes())],"head":head}
 pending={"rawHex":pendingraw.hex(),"peer":["127.0.0.1",9004],"reason":"UNADMITTED_AT_OWNED_STOP","admittedFrames":1,"run":run,"epoch":epoch,"boot":boot,"modelStepComputed":False,"sensorSent":False}
 (out/"pending-servo.json").write_bytes(canon(pending)+b"\n")
 drainer=StageDrainer(out/"ap-stage",run,epoch,boot)
 records=[];seq=0
 for frame,kinds in ((0,[10,11,12,13,14,20,21,24]),(1,[10,11,12])):
  for kind in kinds:
   arg=1200 if kind==10 else 40 if kind==11 else 0;result=40 if kind==11 else 0
   records.append(EVENT.pack(seq,frame,kind,321,100_000_000+seq*1000,100_000_010+seq*1000,arg,0,result));seq+=1
 drainer.feed(b"".join(records));stage=drainer.finish(ap_exit=0,eof=True)
 cfg=dict(context,runtimeCandidateSHA256="a"*64,APSHA256="f"*64,maximumSeconds=180,externalRecordingPolicy={"amendmentSHA256":clockopts["source_amendment"]})
 options={"expected_host_anchor":anchor,"expected_stage_anchor":stage["terminalSHA256"],"expected_clock_anchor":clockopts["expected_anchor"],"source_amendment":clockopts["source_amendment"],"maximum_seconds":180}
 return {"context":context,"config":cfg,"publication":pub,"clockOptions":clockopts,"mainAnchor":anchor,"clockAnchor":clockopts["expected_anchor"],"stage":stage,"pending":pending,"options":options,"frames":1,"fixtureProvenance":"SYNTHETIC_ORIGINAL_FORMAT_NOT_ACTUAL_ACTORS_OR_PRIMING"}
