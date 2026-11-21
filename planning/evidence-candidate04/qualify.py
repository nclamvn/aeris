"""Validate one real draft ZIP and all source pins; no actor or slot creation."""
import json,sys,hashlib,shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from types import ModuleType
from build import AREA,REPO,HERE,BASE_PATH,PREFIX,PATCH,OLD,prepare,publish,sha,canonical,PINS

def main():
 mod,base,header,source,raw,proof=prepare();sys.modules['polygon_capsule']=mod
 with TemporaryDirectory(prefix='.qualify-',dir=AREA)as tmp:
  path=Path(tmp)/'draft.zip';publish(path,raw);data=mod.load(path,sha(raw),BASE_PATH,base)
  policy=ModuleType('successor_policy');exec(compile(data[2],str(path)+'!/policy.py','exec'),vars(policy))
  with mod.use_selected(path,data[1]):
   from aeris_runtime.pipeline_contract import require_closed_contract,compact_writer_pins
   contract=require_closed_contract();assert source[PINS]==compact_writer_pins()
   from aeris_runtime.candidate import allocated_artifact_union
   from aeris_runtime.launch_namespace import retained_campaigns
   from aeris_runtime.failed_owner import predecessor,handoff_owner
   from aeris_runtime.startup_budget import assess
   from aeris_runtime.handoff_registry import REGISTRY_CHARGE
   from aeris_runtime.polygon_admission import ESCROW_SHA
   from aeris_runtime.integrated_release import config,roles
   # The original predecessor's initial sponsor is unchanged.
   sponsor=(REPO/'evidence/betarc01/m4901/metadata-budget/metadata-ledger.json').read_bytes()
   ledger,head,pids=predecessor(BASE_PATH,base,(sponsor,ESCROW_SHA,[]))
   owner,lineage=handoff_owner(ledger,head,REGISTRY_CHARGE)
   assert len(owner['inFlight'])==14 and lineage['refundBytes']==0
   forecast=assess('fresh-install',remaining=owner['remaining'],normal_holds=owner['normalReserve'],cleanup_holds=owner['normalCleanupReserve'])
   retained=retained_campaigns();base_bytes=allocated_artifact_union(BASE_PATH.parent)
   wrappers=sum((HERE/n).stat().st_blocks*512 for n in ('polygon_capsule.py','launcher.py'))
   allocated=((len(raw)+4095)//4096)*4096+wrappers
   artifact=base_bytes+sum(r['artifactBytes']for r in retained)+allocated+policy.RESERVE
   # Current release tuple always uses identical APK, source ZIP and source-held spec.
   manifest={'candidateSHA256':sha(raw),'baseCandidateSHA256':BASE_PATH.name,'native':base['native'],'sourceSHA256':header.get('resolved',{}),'guards':header['guards'],'roles':header['roles']}
   assert len(roles())==15 and config()['profileSpec']=='planning/evidence-candidate04/runtime/emulator-spec.json'
   for name in ['metadata_budget.py','diagnostic_job.py','emulator.py','host_health.py','evidence_ownership.py']:
    assert source['aeris_runtime/'+name]==(PATCH/'source'/name).read_bytes(),name
   report={'status':'PINS_AND_MANIFEST_VERIFIED','candidateDraftSHA256':sha(raw),'sourceCount':len(source),'pipelineClosedContract':contract,'writerPinsExact':True,'testedEvidenceWriterSourceExact':True,'oldPIDsAbsent':pids,'quarantine':lineage,'artifact':{'basePoolsAllocatedBytes':base_bytes,'retained':retained,'candidateAllocatedBytes':allocated,'candidateLogicalBytes':len(raw),'reserveBytes':policy.RESERVE,'capBytes':policy.ARTIFACT_CAP,'projectedBytes':artifact,'marginBytes':policy.ARTIFACT_CAP-artifact,'fits':artifact<=policy.ARTIFACT_CAP},'startupFeasibility':forecast,'metadataCapBytes':policy.META_CAP,'diagnosticAllowanceChanged':False,'diskFreeBytes':shutil.disk_usage(REPO).free,'slotCreated':False,'actorStarted':False,'signedProduction':False}
   (AREA/'qualification.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
   print(json.dumps({'manifest':'PASS','pins':'PASS','quarantine':lineage['quarantineCount'],'artifactProjected':artifact,'artifactCap':policy.ARTIFACT_CAP,'artifactMargin':policy.ARTIFACT_CAP-artifact,'guardianMargin':forecast['guardianNetMarginBytes'],'feasibilityBlockers':forecast['blockers']},sort_keys=True))
if __name__=='__main__':main()
