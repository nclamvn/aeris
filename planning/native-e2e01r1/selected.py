"""Direct sealed predecessor, one causal writer-scan optimization."""
from pathlib import Path
from contextlib import contextmanager
from types import SimpleNamespace
import hashlib,importlib.util,json,os,sys
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1];HERE=AREA/'runtime'
BASE_PATH=REPO/'evidence/nativejournal17/candidates/99a987c3efafb146bdd3c241787602e4b4d305ead11ce1e6a21164b9f735656d'
old=SimpleNamespace(HERE=REPO/'planning/native-e2e01/runtime')
sys.path[:0]=[str(HERE),str(BASE_PATH/'source'),str(REPO)]
os.environ.update(AERIS_REPOSITORY_ROOT=str(REPO),AERIS_CANDIDATE_DIR=str(BASE_PATH),AERIS_CANDIDATE_SHA256=BASE_PATH.name,PYTHONDONTWRITEBYTECODE='1')
import launcher
from polygon_capsule import use_selected,canonical
from writer_scan import optimized
@contextmanager
def selection():
 base=launcher.current_base(BASE_PATH)
 spec=importlib.util.spec_from_file_location('retained_native_e2e_loader',old.HERE/'polygon_capsule.py');prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
 _,s,_,_=prior.load(old.HERE/'polygon-capsule.zip','2f6945fbb9db7185860e35e9180fa1c40620958dc43694c6741f4c984cec0675',BASE_PATH,base);s=dict(s)
 for n,raw in list(s.items()):
  if n.endswith('.py')or n in ('aeris_runtime/assets/integrated-release.json','emulator-spec.json','avd-index.ini'):
   raw=raw.replace(b'native-e2e01',b'native-e2e01r1')
   for a,b in zip(('m6601','m6602','m6603','r983','m6604','r984'),('m6701','m6702','m6703','r985','m6704','r986')):raw=raw.replace(a.encode(),b.encode())
   s[n]=raw
 s['aeris_runtime/pipeline_contract.py']=optimized(s['aeris_runtime/pipeline_contract.py'])
 spec=json.loads(s['emulator-spec.json']);spec['prerequisites']['avdIndex']['sha256']=hashlib.sha256(s['avd-index.ini']).hexdigest();s['emulator-spec.json']=canonical(spec)
 block="""    area=repo/'planning/native-e2e01/runtime'
    capsule,item=read_regular(area/'polygon-capsule.zip',52*1024,immutable=True)
    require(sha(capsule)=='2f6945fbb9db7185860e35e9180fa1c40620958dc43694c6741f4c984cec0675','RETAINED_NATIVE_E2E01_BYTES')
    with ZipFile(BytesIO(capsule))as package:bootstrap=json.loads(package.read('manifest.json'))['bootstrap']
    charged=item.st_blocks*512
    for name,pin in bootstrap.items():
        wrapper,item=read_regular(area/name,16384,immutable=False);require(sha(wrapper)==pin,'RETAINED_NATIVE_E2E01_BOOTSTRAP');charged+=item.st_blocks*512
    spec,item=read_regular(area/'emulator-spec.json',65536,immutable=True);require(sha(spec)=='32e96ded2662ba70690c2be1389a493c44aac4f3ed4c3f0cc8484fb02f0ac22a','RETAINED_NATIVE_E2E01_SPEC');charged+=item.st_blocks*512
    require(not(repo/'evidence/betarc01/m6601').exists()and not(repo/'evidence/betarc01/reports/native-e2e01-ownership').exists(),'NATIVE_E2E01_PREFLIGHT_ONLY')
    result.append({'name':'native-e2e01','sha256':sha(capsule),'artifactBytes':charged,'diagnosticActualBytes':0,'spentAttempts':0,'failedOwnerRefundBytes':0})
"""
 n='aeris_runtime/launch_namespace.py';assert s[n].count(b'    return result\n')==1;s[n]=s[n].replace(b'    return result\n',block.encode()+b'    return result\n')
 with use_selected(HERE/'polygon-capsule.zip',s):
  from aeris_runtime.integrated_release import compatible_plan
  s['aeris_runtime/assets/release-plan-h13.json']=canonical(compatible_plan())
 with use_selected(HERE/'polygon-capsule.zip',s):yield base,s
