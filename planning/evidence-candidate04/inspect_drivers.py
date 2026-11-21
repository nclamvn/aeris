"""Actual inspect-only CLI branches for all roles, no launch permit or actor."""
import importlib.util,json,os,sys
from pathlib import Path
from contextlib import redirect_stdout
from io import StringIO
from types import SimpleNamespace
from sealed_selection import AREA,REPO,HERE,BASE_PATH,PIN,selection
from contextlib import ExitStack

spec=importlib.util.spec_from_file_location('successor_supervisor',REPO/'planning/betarc01/evidence-candidate04-supervisor.py');sup=importlib.util.module_from_spec(spec);spec.loader.exec_module(sup)
checked=[]
with selection()as(base,source),ExitStack()as stack:
 from aeris_runtime.integrated_release import config,roles
 from aeris_runtime.runtime_zip import inspect_driver
 from aeris_runtime import polygon_admission as scope
 from aeris_runtime.fence_component import SupervisorFence,observe_lock
 from aeris_runtime.handoff_registry import _asset
 from aeris_runtime.pipeline_contract import require_closed_contract
 from aeris_runtime.admission_supervisor import read_predecessor
 from polygon_capsule import load,canonical,sha
 seal=load(HERE/'polygon-capsule.zip',PIN,BASE_PATH,base)[0]
 assets,_=_asset();locks=[Path(r['path'])for r in assets['locks']]+[REPO/'evidence/betarc01/m5401/metadata-budget/metadata-ledger.lock',REPO/'evidence/betarc01/release-runtime-beta-sim-integrated02-r2/lock']
 identities=[observe_lock(p)for p in locks];assert identities[:4]==assets['locks']and len({(r['dev'],r['ino'])for r in identities})==6
 fence=SupervisorFence.acquire(*locks,expected=identities);stack.callback(fence.close)
 read_predecessor(BASE_PATH,base)
 pins=sha(canonical({**base['sourceSHA256'],**seal['resolved']}));identity=sha(canonical({'candidate':PIN,'pins':pins}))
 cut=json.loads((AREA/'admission.stdout').read_bytes())
 selected=scope.Selection(PIN,identity,config()['profileSpec'],sha(source['emulator-spec.json']),seal['resolved']['aeris_runtime/assets/release-plan-h13.json'],pins,seal['resolved']['aeris_runtime/admission_supervisor.py'],seal['resolved']['aeris_runtime/selected_history.py'],fence,os.getpid(),require_closed_contract()['sourcePinsSHA256'],cut['artifactProjectedBytes'],str(HERE/'launcher.py'))
 stack.enter_context(scope.select(selected))
 # Selection binds readonly source. No AdmissionWriter/permit/claim is created.

 for name,row in roles().items():
  inputs=sup.role_inputs(name,base,SimpleNamespace(image=None,gate_proof=[]),dispatchable=False)
  argv=sup.driver_args(name,row,REPO/config()['profileSpec'],inputs)
  with redirect_stdout(StringIO())as output:receipt=inspect_driver(name,HERE/'polygon-capsule.zip',PIN,argv)
  result=json.loads(output.getvalue())
  assert result['status']=='DRIVER_ARTIFACT_PATHS_VERIFIED'and result['slot']==row['slot']and result['actorsStarted']is False and result['slotCreated']is False
  checked.append({'role':name,'slot':row['slot'],'programSHA256':receipt['programSHA256'],'status':result['status']})
value={'status':'PASS_INSPECT_ONLY_NOT_ACTOR_ADMISSION','candidateSHA256':PIN,'roles':checked,'actorsStarted':False,'slotsCreated':False,'count':len(checked)}
(AREA/'driver-inspection.json').write_text(json.dumps(value,sort_keys=True,indent=2)+'\n')
print(json.dumps({'status':value['status'],'count':len(checked)}))
