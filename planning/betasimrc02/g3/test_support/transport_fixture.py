"""QA-only synthetic original-format transport, independent mavgen oracle packets.
No sockets, commands, operational MAVLink writer or Android actors.
"""
from pathlib import Path
import copy,hashlib,importlib.util,json,zlib
ROOT=Path(__file__).resolve().parents[4]
spec=importlib.util.spec_from_file_location("qa_pinned_mavgen_oracle",ROOT/"pilot/apstream40/oracle-v1.py")
oracle=importlib.util.module_from_spec(spec);spec.loader.exec_module(oracle)
from pilot.betaintegrated01.control01.mavlink import Framer,observe
from pilot.betaintegrated01.runtime.ap_stage import canonical
ZERO="0"*64
CONTEXT={"run":"qa-g3-new-ap","epoch":"a"*32,"boot":"b"*32,"operator":"ROOT-LAB","generation":"c"*32,"profileId":"WORKBENCH_SIM_V1"}
def packet(kind,sequence=0,system=42,component=1,airborne=False):
 m=oracle.MAVLink(None,srcSystem=system,srcComponent=component);m.seq=sequence
 if kind=="heartbeat":q=oracle.MAVLink_heartbeat_message(2,3,128 if airborne else 0,0,4,3)
 else:q=oracle.MAVLink_global_position_int_message(1200,106000000,1060000000,30000,4000 if airborne else 0,0,0,0,0)
 return q.pack(m)
def passive(kind,sequence,when,*,system=42,component=1,airborne=False):
 raw=packet(kind,sequence,system,component,airborne);f=Framer();q=observe(f.feed(raw,when)[0]);q.update(newSequenceObservation=system==42 and component==1)
 return {"eventKind":"PASSIVE_FRAME","data":q}
def fixture(path,*,mutation=None,context=None,airborne=False,extra_events=()):
 path=Path(path);context=dict(context or CONTEXT);start=10_000_000_000
 events=[passive("heartbeat",0,start,airborne=airborne),passive("position",1,start+1_000_000,airborne=airborne)]
 if mutation=="bad_crc":
  raw=bytearray.fromhex(events[1]["data"]["wireHex"]);raw[-1]^=1;events[1]["data"]["wireHex"]=raw.hex()
 elif mutation=="claimed_fields":events[0]["data"]["fields"]["armed"]=not events[0]["data"]["fields"]["armed"]
 elif mutation=="foreign_source":events=[passive("heartbeat",0,start,system=43),passive("position",1,start+1_000_000,system=43)]
 elif mutation=="foreign_component":events=[passive("heartbeat",0,start,component=2),passive("position",1,start+1_000_000,component=2)]
 elif mutation=="native_connected":events.append({"eventKind":"NATIVE_CONNECTED","data":{}})
 elif mutation=="pending_forward":events.append({"eventKind":"PENDING_FORWARD_BYTES","data":{}})
 elif mutation=="time_regression":events[1]["data"]["monotonicNs"]=start-1
 events.extend(extra_events)
 head=ZERO;rows=[]
 for n,event in enumerate(events):
  event=copy.deepcopy(event);event["data"].update(_boot=("d"*32 if mutation=="old_boot" else context["boot"]),_observedHostNs=start+n*1_000_000)
  body={"v":2,"run":context["run"],"epoch":context["epoch"],"segment":0,"seq":n,"previous":head,"kind":"EVENT","frame":0,"payload":event}
  raw=canonical(body);head=hashlib.sha256(bytes.fromhex(head)+raw).hexdigest();rows.append(canonical({"body":body,"crc32":format(zlib.crc32(raw),"08x"),"sha256":head})+b"\n")
 rawdir=path/"raw";directory=rawdir/"transport-journal";directory.mkdir(parents=True,exist_ok=False)
 (directory/"segment-000000.jsonl").write_bytes(b"".join(rows))
 projection={"run":context["run"],"epoch":context["epoch"],"boot":context["boot"],"rawPrefixMeaning":"APPEND_EVENT_RETURNED_AFTER_ORIGINAL_FSYNC","rawJournalCommittedSequence":len(rows)-1,"rawJournalCommittedHead":head}
 (rawdir/"transport-state.json").write_bytes(canonical(projection)+b"\n")
 return {"root":path,"context":context},projection
