"""Direct sealed predecessor, one causal writer-scan optimization."""
from pathlib import Path
from contextlib import contextmanager
from types import SimpleNamespace
import hashlib,importlib.util,json,os,sys
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1];HERE=AREA/'runtime'
BASE_PATH=REPO/'evidence/nativejournal17/candidates/99a987c3efafb146bdd3c241787602e4b4d305ead11ce1e6a21164b9f735656d'
old=SimpleNamespace(HERE=REPO/'planning/native-e2e01r2/runtime')
sys.path[:0]=[str(HERE),str(BASE_PATH/'source'),str(REPO)]
os.environ.update(AERIS_REPOSITORY_ROOT=str(REPO),AERIS_CANDIDATE_DIR=str(BASE_PATH),AERIS_CANDIDATE_SHA256=BASE_PATH.name,PYTHONDONTWRITEBYTECODE='1')
import launcher
from polygon_capsule import use_selected,canonical
@contextmanager
def selection():
 base=launcher.current_base(BASE_PATH)
 spec=importlib.util.spec_from_file_location('retained_native_e2e_loader',old.HERE/'polygon_capsule.py');prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
 _,s,_,_=prior.load(old.HERE/'polygon-capsule.zip','48dfc86857ce76bf93ce87614df949789462eae6abbefa1123d798644da159a6',BASE_PATH,base);s=dict(s)
 for n,raw in list(s.items()):
  if n.endswith('.py')or n in ('aeris_runtime/assets/integrated-release.json','emulator-spec.json','avd-index.ini'):
   raw=raw.replace(b'native-e2e01r2',b'native-e2e01r3')
   for a,b in zip(('m6801','m6802','m6803','r987','m6804','r988'),('m6901','m6902','m6903','r989','m6904','r990')):raw=raw.replace(a.encode(),b.encode())
   s[n]=raw
 spec=json.loads(s['emulator-spec.json']);spec['prerequisites']['avdIndex']['sha256']=hashlib.sha256(s['avd-index.ini']).hexdigest();s['emulator-spec.json']=canonical(spec)
 block="""    area=repo/'planning/native-e2e01r2/runtime'
    capsule,item=read_regular(area/'polygon-capsule.zip',52*1024,immutable=True)
    require(sha(capsule)=='48dfc86857ce76bf93ce87614df949789462eae6abbefa1123d798644da159a6','RETAINED_NATIVE_E2E01_BYTES')
    with ZipFile(BytesIO(capsule))as package:bootstrap=json.loads(package.read('manifest.json'))['bootstrap']
    charged=item.st_blocks*512
    for name,pin in bootstrap.items():
        wrapper,item=read_regular(area/name,16384,immutable=False);require(sha(wrapper)==pin,'RETAINED_NATIVE_E2E01_BOOTSTRAP');charged+=item.st_blocks*512
    spec,item=read_regular(area/'emulator-spec.json',65536,immutable=True);require(sha(spec)=='ee27253d0100a9a058121b0bb4274d1932262728f4f125c1a317cf714e03e3de','RETAINED_NATIVE_E2E01_SPEC');charged+=item.st_blocks*512
    require((repo/'evidence/betarc01/m6801').is_dir()and(repo/'evidence/betarc01/reports/native-e2e01r2-ownership').is_dir(),'NATIVE_E2E01R2_RETAINED_FAILURE')
    prefix=repo/'evidence/betarc01/reports/native-e2e01r2-supervisor'
    terminal,info=read_regular(prefix.with_suffix('.terminal'),4096,immutable=False)
    require(sha(terminal)=='70f9a93a88ce562d766777397c99ec9994f90114b9f4c296be8a16fb8fa960e1','R2_EXACT_FAILED_CAPTURE')
    record=json.loads(terminal);require(record['rootExit']==1 and record['captureComplete']is True,'R2_CAPTURE_COMPLETE')
    for pid in(record['rootPID'],record['controllerPID']):
        try:os.kill(pid,0)
        except ProcessLookupError:continue
        raise ValueError('R2_FAILED_PRODUCER_PRESENT')
    diagnostic=sum(prefix.with_suffix('.'+n).stat().st_blocks*512 for n in('control','stdout','stderr','terminal'))
    result.append({'name':'native-e2e01r2','sha256':sha(capsule),'artifactBytes':charged,'diagnosticActualBytes':diagnostic,'spentAttempts':1,'failedOwnerRefundBytes':0})
"""
 n='aeris_runtime/launch_namespace.py';assert s[n].count(b'    return result\n')==1;s[n]=s[n].replace(b'    return result\n',block.encode()+b'    return result\n')
 n='aeris_runtime/escrow_codec.py';v=s[n].decode();needle="('m6201','m6202','m6203','r975','m6204','r976')";assert v.count(needle)==1;v=v.replace(needle,needle+",('m6801','m6802','m6803','r987','m6804','r988')");s[n]=v.encode()
 n='aeris_runtime/fresh_transport.py';v=s[n].decode();assert v.count("self.owner.candidate / 'native.apk'")==1 and v.count("owner.candidate / 'native.apk'")==2
 v=v.replace("self.owner.candidate / 'native.apk'",'candidate_apk(self.owner)').replace("owner.candidate / 'native.apk'",'candidate_apk(owner)')
 v+='\ndef candidate_apk(owner):\n    return owner.candidate.parent/owner.digest/\'native.apk\'\n'
 s[n]=v.encode()
 for name in ('native-failure-proof.json','native-failure-plan.json'):s['aeris_runtime/assets/'+name]=(AREA/name).read_bytes()
 n='aeris_runtime/failed_owner.py';v=s[n].decode();v=__import__('re').sub(r'\bproof\(\)', 'legacy_proof()',v);v=__import__('re').sub(r'\bcurrent_plan\(\)', 'legacy_current_plan()',v)
 assert v.count('def predecessor(')==v.count('def handoff_owner(')==1
 v=v.replace('def predecessor(', 'def predecessor_before_r2(').replace('def handoff_owner(', 'def handoff_before_r2(')
 needle='p=legacy_proof();plan=legacy_current_plan();home=repository();asset,asset_sha=_asset()';assert v.count(needle)==1;v=v.replace(needle,'p=proof();plan=current_plan();home=repository();asset,asset_sha=_asset()')
 v+='\n'+(AREA/'retained_native.py').read_text();s[n]=v.encode()
 n='aeris_runtime/inventory.py';v=s[n].decode();needle='HISTORICAL_RELEASE_NAMES=';at=v.index(needle);end=v.index('\n',at)
 v=v[:end]+"\nHISTORICAL_RELEASE_NAMES=(*HISTORICAL_RELEASE_NAMES,'release-runtime-native-e2e01r2')\n"+v[end:];s[n]=v.encode()
 with use_selected(HERE/'polygon-capsule.zip',s):
  from aeris_runtime.integrated_release import compatible_plan
  s['aeris_runtime/assets/release-plan-h13.json']=canonical(compatible_plan())
 with use_selected(HERE/'polygon-capsule.zip',s):yield base,s
