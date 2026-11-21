"""Readonly residual/quarantine proposal from the actual R1 failure."""
import json,hashlib,os,sys
from pathlib import Path
from copy import deepcopy
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1]
sys.path.insert(0,str(AREA/'runtime-r1'))
import launcher
os.environ.update(AERIS_REPOSITORY_ROOT=str(REPO),AERIS_CANDIDATE_DIR=str(launcher.BASE_PATH),AERIS_CANDIDATE_SHA256=launcher.BASE)
sys.path[:0]=[str(launcher.BASE_PATH/'source'),str(REPO)]
from polygon_capsule import load_base,load,sha,use_selected

def main():
 _,source,_,_=load(launcher.BUNDLE,sha(launcher.BUNDLE.read_bytes()),launcher.BASE_PATH,load_base(launcher.BASE_PATH))
 current=REPO/'evidence/betarc01/m5301/metadata-budget/metadata-ledger.json';raw=current.read_bytes();state=json.loads(raw)
 with use_selected(launcher.BUNDLE,source):
  from aeris_runtime.polygon_admission import cold_owner,ESCROW_SHA
  from aeris_runtime.handoff_registry import REGISTRY_CHARGE
  from aeris_runtime.resource_model import OWNER_CAPS
  old,_=cold_owner((REPO/'evidence/betarc01/m4901/metadata-budget/metadata-ledger.json').read_bytes(),ESCROW_SHA,REGISTRY_CHARGE)
  assert state['phase']=='FAILURE_DRAIN'and state['closed']is False and state['failed']=='ValueError:CAMPAIGN_SELECTED_ATTEMPT_SOURCE_BOUND'
  assert not set(old['inFlight'])&set(state['inFlight'])
  quarantine={**deepcopy(old['inFlight']),**deepcopy(state['inFlight'])}
  sums={k:0 for k in dict(OWNER_CAPS)}
  for claim in quarantine.values():
   for k,v in claim.items():sums[k]+=v
  held={k:state['remaining'][k]+state['normalReserve'].get(k,0)+state['normalCleanupReserve'].get(k,0)+sums[k] for k in sums}
  within={k:v<=dict(OWNER_CAPS)[k] for k,v in held.items()}
  assert all(within.values()),{k:held[k] for k in held if not within[k]}
  allfiles={}
  for root in ('evidence/betarc01/m5301','evidence/betarc01/release-runtime-beta-sim-integrated02','evidence/betarc01/reports/beta-sim-integrated02-ownership','.local/betaintegrated01/betasim-runtime-beta-sim-integrated02'):
   path=REPO/root
   for item in path.rglob('*'):
    if item.is_file():allfiles[str(item.relative_to(REPO))]={'sha256':sha(item.read_bytes()),'bytes':item.stat().st_size,'mode':item.stat().st_mode&511}
  for item in (REPO/'evidence/betarc01/reports').glob('beta-sim-integrated02-*'):
   if item.is_file():allfiles[str(item.relative_to(REPO))]={'sha256':sha(item.read_bytes()),'bytes':item.stat().st_size,'mode':item.stat().st_mode&511}
  value={'status':'RESIDUAL_VECTOR_FITS_PENDING_SOURCE_BOUND_HANDOFF','failedLedgerSHA256':sha(raw),'quarantineCount':len(quarantine),'quarantineBytes':sum(sums.values()),'quarantine':quarantine,'quarantineSHA256':sha((json.dumps(quarantine,sort_keys=True,separators=(',',':'))+'\n').encode()),'ownerBounds':within,'remaining':state['remaining'],'normalReserve':state['normalReserve'],'normalCleanupReserve':state['normalCleanupReserve'],'files':allfiles,'sourceIdentity':state['sourceIdentity'],'rootPID':state['rootPID'],'controllerPID':39776,'actorStarted':False,'slotCreated':True,'APKInstalled':False,'SITLStarted':False,'writerAndBaselineCommitProven':True,'refundedBytes':0,'rightsGranted':False}
  (AREA/'failed-owner-proposal.json').write_text(json.dumps(value,sort_keys=True,indent=2)+'\n')
  print(json.dumps({k:v for k,v in value.items()if k not in('files','quarantine','remaining','normalReserve','normalCleanupReserve')},sort_keys=True,indent=2))
if __name__=='__main__':main()
