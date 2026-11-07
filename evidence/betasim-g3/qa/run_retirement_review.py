"""Cold retirement ACK joins against actual full-frame/clock synthetic originals."""
from pathlib import Path
import hashlib,json,os,sys
ROOT=Path(__file__).resolve().parents[3];SRC=ROOT/'planning/betasimrc02/g3/runtime/source';os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);sys.path[:0]=[str(SRC),str(ROOT)]
from aeris_runtime import g3_lifecycle as life
from aeris_runtime.metadata_budget import encoded
from planning.betasimrc02.g3.test_lifecycle import JoinedG3
QA=Path(__file__).parent;path=SRC/'aeris_runtime/g3_lifecycle.py';sha=hashlib.sha256(path.read_bytes()).hexdigest();rows=[]
def run(name,mutate=None,accept=False):
 t=JoinedG3();t.setUp()
 try:
  o,c,f,q=t.setup();p=c['root']/'raw/backend-result.json';v=json.loads(p.read_bytes())
  if mutate:mutate(v);p.write_bytes(encoded(v))
  try:life.verify_complete_capture(o,c);actual=True;error=None
  except (ValueError,AssertionError,KeyError,TypeError)as e:actual=False;error=str(e)
  rows.append({'name':name,'expectedAccepted':accept,'actualAccepted':actual,'pass':actual==accept,'error':error})
 finally:t.doCleanups()
run('positive-full-raw-and-clock',accept=True)
run('ack-framecount-must-equal-admitted',lambda v:v['g3RetirementAck'].update(completedFrames=999))
run('ack-request-original-SHA',lambda v:v['g3RetirementAck'].update(requestSHA256='f'*64))
run('ack-main-anchor-must-be-actual',lambda v:v['g3RetirementAck'].update(journalAnchor={'sha256':'f'*64}))
run('ack-pending-servo-must-be-original',lambda v:v['g3RetirementAck']['pendingUnadmitted'].update(rawHex='00'*40))
run('ack-no-normal-flight-credit',lambda v:v['g3RetirementAck'].update(normalMissionAccepted=True))
report={'format':'aeris-g3-independent-cold-retirement-review','version':1,'provenance':'SYNTHETIC_ORIGINAL_FORMAT_NO_ACTOR','verifierPatched':False,'tests':rows,'count':len(rows),'passed':sum(x['pass']for x in rows),'sourceSHA256':sha,'sourceStable':sha==hashlib.sha256(path.read_bytes()).hexdigest(),'flightAcceptance':False};report['status']='PASS'if all(x['pass']for x in rows)else'FAIL';p=QA/('retirement-review%02d.json'%(len(list(QA.glob('retirement-review*.json')))+1));p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'status':report['status'],'passed':report['passed'],'count':report['count'],'report':str(p)}))
