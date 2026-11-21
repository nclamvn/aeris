"""Cold verify the exact closed prefix; never repair, retry, or grant flight."""
import argparse,json,os,sys
from pathlib import Path
AREA=Path(__file__).resolve().parent
RUNTIME=AREA/'runtime-r2';REPO=AREA.parents[1]
sys.path.insert(0,str(RUNTIME))
from polygon_capsule import BASE,FIRST,load,load_base,sha,canonical,use_selected
BASE_PATH=REPO/'evidence/nativejournal17/candidates'/BASE
BUNDLE=RUNTIME/'polygon-capsule.zip'

def verify(count):
 lock=json.loads((AREA/'release-lock-r2.json').read_bytes());digest=lock['candidate']['sha256']
 os.environ.update(AERIS_REPOSITORY_ROOT=str(REPO),AERIS_CANDIDATE_DIR=str(BASE_PATH),AERIS_CANDIDATE_SHA256=BASE)
 sys.path[:0]=[str(BASE_PATH/'source'),str(REPO)]
 base=load_base(BASE_PATH);seal,source,_,_=load(BUNDLE,digest,BASE_PATH,base)
 source_pins=sha(canonical({**base['sourceSHA256'],**seal['resolved']}))
 identity=sha(canonical({'candidate':digest,'pins':source_pins}))
 with use_selected(BUNDLE,source):
  from aeris_runtime.integrated_release import config,metadata_root
  from aeris_runtime.metadata_campaign import Escrow
  from aeris_runtime.runtime_zip import verified_next
  escrow=Escrow(metadata_root(),digest,config());state,head,versions=escrow.read()
  if state is None or state['active']is not None or state['sourceIdentity']!=identity:raise ValueError('PREFIX_UNCLEAN_OR_FOREIGN')
  if escrow.verify_closed_versions(state)!=state['completed']or state['completed']!=count:raise ValueError('PREFIX_WRONG_COUNT')
  for item in state['history']:
   ledger=json.loads((REPO/'evidence/betarc01'/item['slot']/'metadata-budget/metadata-ledger.json').read_bytes())
   try:os.kill(ledger['rootPID'],0)
   except ProcessLookupError:pass
   else:raise ValueError('PREFIX_PRODUCER_PID_PRESENT_NO_NEW_AUTHORITY')
  next_role=verified_next(escrow,FIRST[count],digest,identity)if count<len(FIRST)else None
  value={'status':'COLD_PREFIX_CLOSED_NEXT_ROLE_ELIGIBILITY_ONLY','candidateSHA256':digest,'sourceIdentity':identity,'completed':count,'history':state['history'],'stateVersions':versions,'escrowSHA256':head,'nextRoleProof':next_role,'flightAcceptance':False,'authorityRestorable':False}
  (AREA/f'r2-prefix-{count:02d}.json').write_text(json.dumps(value,sort_keys=True,indent=2)+'\n');print(json.dumps(value,sort_keys=True))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False);p.add_argument('completed',type=int,choices=range(1,16));verify(p.parse_args().completed)
