"""Publish exactly one admitted-size candidate, never an actor permit."""
import json,sys
from pathlib import Path
from build import AREA,REPO,HERE,BASE_PATH,SLOTS,PREFIX,prepare,publish,sha

def main():
 mod,base,header,source,raw,proof=prepare();sys.modules['polygon_capsule']=mod
 q=json.loads((AREA/'qualification.json').read_bytes())
 assert q['candidateDraftSHA256']==sha(raw)and q['artifact']['fits']and q['writerPinsExact']
 assert q['artifact']['capBytes']==40*2**20+404*1024 and q['artifact']['reserveBytes']==5*2**20
 for slot in SLOTS:assert not (REPO/'evidence/betarc01'/slot).exists(),slot
 publish(HERE/'emulator-spec.json',source['emulator-spec.json'])
 publish(HERE/'polygon-capsule.zip',raw)
 seal,resolved,_,physical=mod.load(HERE/'polygon-capsule.zip',sha(raw),BASE_PATH,base)
 assert source==resolved and seal['resolved']=={name:sha(data)for name,data in resolved.items()}
 with mod.use_selected(HERE/'polygon-capsule.zip',resolved):
  from aeris_runtime.pipeline_contract import require_closed_contract
  require_closed_contract()
 def ref(path):return {'path':str(path.relative_to(REPO)),'sha256':sha(path.read_bytes()),'bytes':path.stat().st_size,'allocatedBytes':path.stat().st_blocks*512}
 result={'status':'SEALED_PINS_VERIFIED_NOT_ACTOR_ADMISSION','candidate':ref(HERE/'polygon-capsule.zip'),'bootstrap':{n:ref(HERE/n)for n in ('launcher.py','polygon_capsule.py')},'profile':ref(HERE/'emulator-spec.json'),'native':base['native'],'baseCandidateSHA256':BASE_PATH.name,'sourceSHA256':seal['resolved'],'roles':seal['roles'],'guards':seal['guards'],'publicationDeadlineNs':2_000_000_000,'artifact':q['artifact'],'predecessorLedgerSHA256':proof['failedLedgerSHA256'],'quarantineCount':14,'quarantineBytes':2285824,'refundedBytes':0,'actorAdmission':False,'automaticRetry':False,'newAPK':False,'signedProduction':False}
 (AREA/'release-lock.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
 print(json.dumps({'status':result['status'],'candidate':result['candidate'],'artifactProjectedBytes':q['artifact']['projectedBytes'],'artifactCapBytes':q['artifact']['capBytes']}))
if __name__=='__main__':main()
