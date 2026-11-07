"""Adversarial cold AP supervisor/clock-probe footer checks; actual validators."""
from pathlib import Path
import hashlib,json,os,sys
ROOT=Path(__file__).resolve().parents[3];SRC=ROOT/'planning/betasimrc02/g3/runtime/source';os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);sys.path[:0]=[str(SRC),str(ROOT)]
from aeris_runtime import g3_lifecycle as life
from aeris_runtime.metadata_budget import encoded
from planning.betasimrc02.g3.test_lifecycle import JoinedG3
QA=Path(__file__).parent;paths=[SRC/'aeris_runtime'/n for n in('g3_lifecycle.py','ap_supervisor.py')];before={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()for p in paths};rows=[]
def run(name,mutation=None,accept=False):
 t=JoinedG3();t.setUp()
 try:
  o,c,f,q=t.setup();p=c['root']/'raw/ap-supervisor-result.json';v=json.loads(p.read_bytes())
  if mutation:mutation(v);p.write_bytes(encoded(v))
  try:life.verify_complete_capture(o,c);actual=True;error=None
  except (ValueError,AssertionError,KeyError,TypeError)as e:actual=False;error=str(e)
  rows.append({'name':name,'expectedAccepted':accept,'actualAccepted':actual,'pass':actual==accept,'error':error})
 finally:t.doCleanups()
run('source-owned-SIGTERM-healthy-footer',accept=True)
run('natural-clean-exit-zero',lambda v:v.update(clockProbeOwnedStopRequested=False,clockProbeAliveBeforeStop=False,clockProbeStopRequestedGuestNs=None,clockProbeExit=0),accept=True)
run('late-console-close-error',lambda v:v.update(error='RawConsole disk failure',parentDrainFinished=False,clockCaptureCloseError='disk failure'))
run('unowned-negative15-is-not-clean',lambda v:v.update(clockProbeOwnedStopRequested=False,clockProbeAliveBeforeStop=False,clockProbeStopRequestedGuestNs=None,clockProbeExit=-15))
run('owned-negative9-remains-failure',lambda v:v.update(clockProbeExit=-9))
run('owned-positive1-remains-failure',lambda v:v.update(clockProbeExit=1))
run('owned-stop-after-exit-is-impossible',lambda v:v.update(clockProbeStopRequestedGuestNs=v['clockProbeExitObservedGuestNs']+1))
run('stage-terminal-hash-substitution',lambda v:v['terminal'].update(terminalSHA256='f'*64))
run('clock-console-incomplete',lambda v:v['clockProbeConsole'].update(captureComplete=False))
run('AP-pipe-no-EOF',lambda v:v.update(EOF=False))
report={'format':'aeris-g3-independent-supervisor-footer-review','version':1,'provenance':'SYNTHETIC_ORIGINAL_FORMAT_WITH_ACTUAL_FRAME_CLOCK_VALIDATORS_NO_ACTORS','verifierPatched':False,'tests':rows,'count':len(rows),'passed':sum(x['pass']for x in rows),'sourceBefore':before,'sourceAfter':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()for p in paths},'flightAcceptance':False};report['status']='PASS'if all(x['pass']for x in rows)and report['sourceBefore']==report['sourceAfter']else'FAIL';p=QA/'supervisor-footer-review.json';p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'status':report['status'],'passed':report['passed'],'count':report['count'],'report':str(p)}))
