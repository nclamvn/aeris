"""Unsealed complete six-role source draft, never an actor selection."""
from contextlib import contextmanager
from pathlib import Path
import importlib.util,json,sys,re
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1]
sp=importlib.util.spec_from_file_location('capture10_base',REPO/'planning/capture10/sealed_selection.py');old=importlib.util.module_from_spec(sp);sp.loader.exec_module(old)
BASE_PATH=old.BASE_PATH
@contextmanager
def selection():
 with old.selection()as(base,s):
  from polygon_capsule import use_selected,canonical,sha
  s=dict(s)
  for p in(REPO/'planning/shortqual12/source').rglob('*'):
   if p.is_file():s['aeris_runtime/'+str(p.relative_to(REPO/'planning/shortqual12/source'))]=p.read_bytes();sys.modules.pop('aeris_runtime.'+p.stem,None)
  for n,raw in list(s.items()):
   if n.endswith('.py')or n in('emulator-spec.json','avd-index.ini'):s[n]=raw.replace(b'capture10',b'shortqual12')
  cfg=json.loads(s['aeris_runtime/assets/integrated-release.json']);cfg['profileSpec']='planning/package13/runtime/emulator-spec.json';s['aeris_runtime/assets/integrated-release.json']=canonical(cfg)
  s['aeris_runtime/raw_retention.py']=re.sub(rb'^ROLE_RUNS = .*$',('ROLE_RUNS = '+repr({r['slot']:r['run']for r in cfg['steps']})).encode(),s['aeris_runtime/raw_retention.py'],flags=re.M)
  spec=json.loads(s['emulator-spec.json']);spec['prerequisites']['avdIndex']['sha256']=sha(s['avd-index.ini']);s['emulator-spec.json']=canonical(spec)
  block="""    area=repo/'planning/capture10/runtime'
    capsule,item=read_regular(area/'polygon-capsule.zip',52*1024,immutable=True)
    require(sha(capsule)=='f9d92c2144fb0cda19a15ecf3bd6094780a6f7146d427a30a2472f753ca80e9b','RETAINED_C10_BYTES')
    with ZipFile(BytesIO(capsule))as package:bootstrap=json.loads(package.read('manifest.json'))['bootstrap']
    charged=item.st_blocks*512
    for name,pin in bootstrap.items():
        wrapper,item=read_regular(area/name,16384,immutable=False);require(sha(wrapper)==pin,'RETAINED_C10_BOOTSTRAP');charged+=item.st_blocks*512
    result.append({'name':'capture10','sha256':sha(capsule),'artifactBytes':charged,'diagnosticActualBytes':0,'spentAttempts':0,'failedOwnerRefundBytes':0})
"""
  assert s['aeris_runtime/launch_namespace.py'].count(b'    return result\n')==1
  s['aeris_runtime/launch_namespace.py']=s['aeris_runtime/launch_namespace.py'].replace(b'    return result\n',block.encode()+b'    return result\n')
  # Supply a coherent role projection before importing any role-dependent graph.
  with use_selected(AREA/'runtime/polygon-capsule.zip',s):
   from aeris_runtime.integrated_release import compatible_plan
   s['aeris_runtime/assets/release-plan-h13.json']=canonical(compatible_plan())
  with use_selected(AREA/'runtime/polygon-capsule.zip',s):yield base,s
