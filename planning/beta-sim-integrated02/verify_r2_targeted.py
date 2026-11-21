"""Finite regression for the final revision's changed handoff/bootstrap boundary."""
import hashlib,json,os,subprocess,sys,time
from pathlib import Path
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1]

def main():
 results=[]
 for case in ('bad-auth','ledger-tampered','producer-exit-before-close'):
  command=[sys.executable,'-B',str(AREA/'test_r2_transaction.py'),'--case',case]
  started=time.monotonic_ns()
  run=subprocess.run(command,cwd=REPO,capture_output=True,timeout=90,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
  for suffix,raw in(('stdout',run.stdout),('stderr',run.stderr)):(AREA/f'r2-targeted-{case}.{suffix}').write_bytes(raw)
  if run.returncode:raise RuntimeError('R2_TARGETED_FAILED:'+case+':'+str(run.returncode))
  value=json.loads(run.stdout);assert value['fixtureRemoved']and value['actorStarted']is False
  results.append({'scenario':case,'elapsedNs':time.monotonic_ns()-started,'exit':run.returncode,'sourceIdentity':value['sourceIdentity'],'stdoutSHA256':hashlib.sha256(run.stdout).hexdigest(),'refusals':value['refusals'],'coldObserver':value['coldObserver']})
  print(json.dumps({'case':case,'status':'PASS'}),flush=True)
 baseline=json.loads((AREA/'r2-bootstrap-mock-final.log').read_bytes())
 assert len({baseline['sourceIdentity'],*(r['sourceIdentity']for r in results)})==1
 report={'status':'PASS','scenarios':4,'sourceIdentity':baseline['sourceIdentity'],'candidateSHA256':baseline['coldObserver']['candidateSHA256'],'cases':['valid',*(r['scenario']for r in results)],'results':results,'actualCampaignZIPAttemptExercised':True,'boundaries':'HOST_INVENTORY_FIXTURE_REAL_COMPONENT_IO_AND_ZIP_METHODS','sealedCandidateAcceptance':False}
 (AREA/'r2-targeted.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
 print(json.dumps({'status':'PASS','scenarios':4,'candidate':report['candidateSHA256']}))
if __name__=='__main__':main()
