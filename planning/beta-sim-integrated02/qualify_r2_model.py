"""Pre-seal source-model qualification; actual readonly pools, no writer/actor."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json,sys,traceback
AREA=Path(__file__).resolve().parent
sys.path.insert(0,str(AREA))
from seal_r2 import draft,publish,bundle,HERE,BASE_PATH,PINS,load,sha,use_selected

def main():
 base,header,source,policy,raw=draft()
 publish(HERE/'emulator-spec.json',source['emulator-spec.json'])
 with TemporaryDirectory(prefix='.qualify-',dir=AREA)as temp:
  path=Path(temp)/'draft.zip';publish(path,raw)
  data=load(path,sha(raw),BASE_PATH,base)
  from types import ModuleType
  p=ModuleType('qualified_draft_policy');exec(compile(policy,str(path)+'!/policy.py','exec'),vars(p))
  with use_selected(path,data[1]):
   from aeris_runtime.integrated_release import config,roles
   from aeris_runtime.storage_profile import profile_contract
   from aeris_runtime.polygon_admission import control_context
   from aeris_runtime.control_publications import authority_obligations
   from aeris_runtime.admission_supervisor import host_entry
   from aeris_runtime.launch_namespace import retained_campaigns
   from aeris_runtime.escrow_codec import context,encode,decode,canonical
   from aeris_runtime.metadata_budget import OWNERS,CLOSING_OWNERS,CLOSURE
   cfg=config();declared=roles();contract=profile_contract()
   assert len(declared)==15 and set(declared)==set(contract['guardianRoleAllocatedBytes'])
   for count in (15,21):
    ctx=context({'steps':[{'slot':f'm{7000+i}'}for i in range(count)]},OWNERS,CLOSING_OWNERS,CLOSURE)
    for completed in (0,count):
     v=dict(release='1'*64,planSHA256='2'*64,mockOnly=True,sourceIdentity='3'*64,remaining=dict(OWNERS),closureRemaining=CLOSURE,closingOwners=dict(CLOSING_OWNERS),completed=completed,active=None,history=[{'slot':s,'terminalSHA256':'4'*64,'ledgerSHA256':'5'*64}for s in ctx.slots[:completed]],exportUsedBytes=0,previousSHA256='6'*64,sequence=2*completed)
     original=canonical(v);assert decode(encode(original,ctx),ctx)==original
   wrappers=sum((HERE/n).stat().st_blocks*512 for n in('launcher.py','polygon_capsule.py'))
   result=host_entry(path,sha(raw),BASE_PATH,base,data,data[3]+wrappers,p,HERE/'launcher.py',None,None,None)
   result['qualificationProvenance']='DRAFT_ZIP_HOST_ENTRY_READONLY_REAL_POOLS_NO_ACTORS'
   result['sealedCandidateQualification']=False
   (AREA/'r2-model-qualification.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
   print(json.dumps(result,sort_keys=True,indent=2))
if __name__=='__main__':main()
