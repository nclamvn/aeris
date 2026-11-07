"""One mutable-runtime integration; byte preimages retained, no actors/candidate."""
from pathlib import Path
import hashlib,json

ROOT=Path(__file__).resolve().parents[2]
STAGE=ROOT/'planning/betaandroid01/runtime/source/aeris_runtime'
HERE=Path(__file__).resolve().parent

def exact(raw,old,new):
 if raw.count(old)!=1:raise ValueError('RC02_EXACT_PATCH:'+old[:90])
 return raw.replace(old,new,1)
def patch(name,changes):
 p=STAGE/name;raw=p.read_text()
 for old,new in changes:raw=exact(raw,old,new)
 p.write_text(raw)

def main():
 marker=ROOT/'evidence/betasimrc02/integration01.json'
 if marker.exists():raise SystemExit('ONE_STAGING_INTEGRATION_NO_RESET')
 patch('release_plan_h13.py',[("  value=validate(json.loads((PACKAGE_ROOT/'assets/release-plan-h13.json').read_bytes()))", "  from .integrated_release import enabled,compatible_plan\n  value=compatible_plan()if enabled()else validate(json.loads((PACKAGE_ROOT/'assets/release-plan-h13.json').read_bytes()))"),
  ("value['historicalMeasurement']=MappingProxyType(value['historicalMeasurement']);_CACHE=MappingProxyType(value)","value['historicalMeasurement']=MappingProxyType(value.get('historicalMeasurement',{}));_CACHE=MappingProxyType(value)"),
  ("def is_role(slot_name,name):return slot_name==slot(name)","def is_role(slot_name,name):return name in plan()['roles']and slot_name==slot(name)")])
 patch('fresh_qualification.py',[("def anchor():\n r=repository();", "def anchor():\n from .integrated_release import enabled,genesis_anchor\n if enabled():return genesis_anchor()\n r=repository();")])
 patch('metadata_budget.py',[("future=plan['totalFutureBytes'];reason=None", "future=plan['totalFutureBytes'];reason=None\n   from .integrated_release import enabled as integrated_enabled\n   from .metadata_campaign import claim as release_claim,future_preview\n   if integrated_enabled():future=future_preview(self.evidence.name,n)['futureBytes']"),
  ("   self._save(value);self._verified_identity=value['sourceIdentity']", "   if reason is None and integrated_enabled():\n    escrow=release_claim(self,n);value.update(remaining=dict(escrow['remaining']),closureRemaining=escrow['closureRemaining'],closingOwners=dict(escrow['closingOwners']),campaignFutureOtherBytes=escrow['futureOtherBytes'],releaseEscrow=escrow,usedUpperBound=n+escrow['entryChargeBytes'])\n   self._save(value);self._verified_identity=value['sourceIdentity']"),
  ("+state['closureRemaining']+LEDGER>CAP", "+state['closureRemaining']+LEDGER+state.get('campaignFutureOtherBytes',0)>CAP")])
 patch('product_runtime.py',[("return self.budget.write('closure'if closing else'external_task',self.root/'reports'/name,raw,closing=closing)","\n  result=self.budget.write('closure'if closing else'external_task',self.root/'reports'/name,raw,closing=closing)\n  if closing and self.closed and getattr(self,'guardian_close_result',{}).get('normalSDKAndGuardianExitZero')is True:\n   from .metadata_campaign import finalize\n   finalize(self)\n  return result"),
  ("  if self.root.name=='m1905':\n   from planning.betaandroid01.fresh.guarded_transport import start_guardian", "  if __import__('aeris_runtime.release_plan_h13',fromlist=['is_role']).is_role(self.root.name,'fresh-install'):\n   from planning.betasimrc02.fresh.guarded_transport import start_guardian"),
  ("  return value\n def start_writer(self):", "  from .integrated_release import enabled,step\n  if enabled():\n   selected=step(self.root.name).get('corpus')\n   if selected:value['releaseCorpus']={'path':selected,'sha256':self.manifest['productInputClosure']['pins'][selected],'kind':step(self.root.name)['kind']}\n  return value\n def start_writer(self):")])
 patch('inventory.py',[("  current_publication=getattr(self._scan_local,'current_publication',None)","  from .integrated_release import enabled,config\n  shared_names={s['slot']for s in config()['steps']}if enabled()else set()\n  shared_roots={self.evidence.parent/n for n in shared_names}\n  current_publication=getattr(self._scan_local,'current_publication',None)"),
  ("p.name in('passive','qa','reports','before-hold02')","p.name in('passive','qa','reports','before-hold02','release-rc02')"),
  ("     if historical:\n      if key not in history_metadata_seen:history_metadata_seen.add(key);history_metadata+=physical\n      return", "     if historical and root not in shared_roots:\n      if key not in history_metadata_seen:history_metadata_seen.add(key);history_metadata+=physical\n      return")])
 patch('mission16.py',[("need(v.get('slot')in('g201','g202','g203','g204')", "from .integrated_release import enabled,roles\n need(v.get('slot')in(tuple(r['slot']for r in roles().values()if r['kind']in('polygon','corridor'))if enabled()else('g201','g202','g203','g204'))")])
 patch('preview10.py',[("future=observer_envelope()['totalFutureBytes']", "future=observer_envelope()['totalFutureBytes']\n from .integrated_release import enabled\n if enabled():\n  from .metadata_campaign import future_preview\n  future=future_preview(evidence.name,current)['futureBytes']")])
 # Compatible Node view of the same manifest, not a second handwritten role plan.
 from importlib.util import spec_from_file_location,module_from_spec
 import os,sys
 os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);sys.path[:0]=[str(STAGE.parent),str(ROOT)]
 from aeris_runtime.integrated_release import compatible_plan
 v=compatible_plan();(STAGE/'assets/release-plan-h13.json').write_text(json.dumps(v,sort_keys=True,separators=(',',':'))+'\n')
 result={'format':'aeris-rc02-staged-runtime-integration','sourceFiles':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()for p in STAGE.glob('*.py')},'AndroidStarted':False,'SITLStarted':False,'oldCandidateWrites':False}
 with marker.open('x')as f:json.dump(result,f,indent=2);f.write('\n')
 print(json.dumps({'status':'STAGED_NOT_RUNTIME_ACCEPTANCE','modules':len(result['sourceFiles'])}))

if __name__=='__main__':main()
