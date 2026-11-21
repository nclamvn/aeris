"""Full closed namespace: retained current-writer metadata remains charged."""
from pathlib import Path
from contextlib import contextmanager
from types import SimpleNamespace
import hashlib,importlib.util,json,os,sys
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1];HERE=AREA/'runtime'
BASE_PATH=REPO/'evidence/nativejournal17/candidates/99a987c3efafb146bdd3c241787602e4b4d305ead11ce1e6a21164b9f735656d'
old=SimpleNamespace(HERE=REPO/'planning/native-e2e01r3/runtime')
sys.path[:0]=[str(HERE),str(BASE_PATH/'source'),str(REPO)]
os.environ.update(AERIS_REPOSITORY_ROOT=str(REPO),AERIS_CANDIDATE_DIR=str(BASE_PATH),AERIS_CANDIDATE_SHA256=BASE_PATH.name,PYTHONDONTWRITEBYTECODE='1')
import launcher
from polygon_capsule import use_selected,canonical
@contextmanager
def selection():
 base=launcher.current_base(BASE_PATH)
 spec=importlib.util.spec_from_file_location('retained_native_e2e_r3',old.HERE/'polygon_capsule.py');prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
 _,s,_,_=prior.load(old.HERE/'polygon-capsule.zip','dddc81eaad0d1dd012747af81f2ffdabc5cca0581c4797ed306aac138b02b1dc',BASE_PATH,base);s=dict(s)
 for n,raw in list(s.items()):
  if n.endswith('.py')or n in ('aeris_runtime/assets/integrated-release.json','emulator-spec.json','avd-index.ini'):
   raw=raw.replace(b'native-e2e01r3',b'native-e2e01r4')
   for a,b in zip(('m6901','m6902','m6903','r989','m6904','r990'),('m7001','m7002','m7003','r991','m7004','r992')):raw=raw.replace(a.encode(),b.encode())
   raw=raw.replace(b'.local/betaintegrated01/betasim-runtime-native-e2e01r4',b'.local/betaintegrated01/betasim-runtime-native-e2e01r3')
   s[n]=raw
 spec=json.loads(s['emulator-spec.json']);spec['prerequisites']['avdIndex']['sha256']=hashlib.sha256(s['avd-index.ini']).hexdigest();s['emulator-spec.json']=canonical(spec)
 block="""    area=repo/'planning/native-e2e01r3/runtime'
    capsule,item=read_regular(area/'polygon-capsule.zip',52*1024,immutable=True)
    require(sha(capsule)=='dddc81eaad0d1dd012747af81f2ffdabc5cca0581c4797ed306aac138b02b1dc','RETAINED_R3_BYTES')
    with ZipFile(BytesIO(capsule))as package:bootstrap=json.loads(package.read('manifest.json'))['bootstrap']
    charged=item.st_blocks*512
    for name,pin in bootstrap.items():
        wrapper,item=read_regular(area/name,16384,immutable=False);require(sha(wrapper)==pin,'RETAINED_R3_BOOTSTRAP');charged+=item.st_blocks*512
    spec,item=read_regular(area/'emulator-spec.json',65536,immutable=True);require(sha(spec)=='1f336497a3b9f5951cc15219f82b45d8b1f4f6202dd09b1000aad6910b34e5b9','RETAINED_R3_SPEC');charged+=item.st_blocks*512
    alias=area/'dddc81eaad0d1dd012747af81f2ffdabc5cca0581c4797ed306aac138b02b1dc'/'native.apk';body,item=read_regular(alias,156275,immutable=True)
    original,olditem=read_regular(repo/'evidence/nativejournal17/candidates/99a987c3efafb146bdd3c241787602e4b4d305ead11ce1e6a21164b9f735656d/native.apk',156275,immutable=True)
    require(sha(body)==sha(original)=='6ead6b3d0173d94a35c77d60748225bf10fb337fc1ed60eee389f1e3c7b8d20f'and(item.st_dev,item.st_ino)==(olditem.st_dev,olditem.st_ino),'RETAINED_R3_KNOWN_CHARGED_NATIVE_INODE')
    charged+=alias.parent.stat().st_blocks*512
    require(not(repo/'evidence/betarc01/m6901').exists()and not(repo/'evidence/betarc01/reports/native-e2e01r3-ownership').exists(),'R3_PREFLIGHT_ONLY')
    result.append({'name':'native-e2e01r3','sha256':sha(capsule),'artifactBytes':charged,'diagnosticActualBytes':0,'spentAttempts':0,'failedOwnerRefundBytes':0})
"""
 n='aeris_runtime/launch_namespace.py';assert s[n].count(b'    return result\n')==1;s[n]=s[n].replace(b'    return result\n',block.encode()+b'    return result\n')
 n='aeris_runtime/inventory.py';v=s[n].decode()
 a="result={'selected':selected.name,'retained':retained.name,'retainedSlot':held['slot'],'allowedReleaseNames':[*HISTORICAL_RELEASE_NAMES,retained.name,selected.name],'actualBytesRemainCurrentMetadata':True,'executionAuthority':False}"
 b="from .failed_owner import proof as failed_proof\n failed=failed_proof();failed_slot=failed['slot'];need(failed_slot=='m6801'and failed['ledgerPath']=='evidence/betarc01/'+failed_slot+'/metadata-budget/metadata-ledger.json'and failed['refundBytes']==0,'DECLARED_RETAINED_CURRENT_FAILURE')\n result={'selected':selected.name,'retained':retained.name,'retainedSlot':held['slot'],'retainedCurrentFailureSlots':(failed_slot,),'allowedReleaseNames':[*HISTORICAL_RELEASE_NAMES,retained.name,selected.name],'actualBytesRemainCurrentMetadata':True,'executionAuthority':False}"
 assert v.count(a)==1;v=v.replace(a,b)
 a="or p.name in (namespace['retainedSlot'],'m4901'):preludes.append(p)";b="or p.name in (namespace['retainedSlot'],'m4901',*namespace['retainedCurrentFailureSlots']):preludes.append(p)";assert v.count(a)==1;v=v.replace(a,b)
 start=v.index("  preludes=[];namespace=release_root_contract();release_names=set(namespace['allowedReleaseNames'])")
 stop=v.index('  from .integrated_release import enabled,config',start)
 body=v[start:stop]
 helper=body.replace('  preludes=[];', ' preludes=[];',1)
 helper=''.join(line[1:]if line.startswith('  ')else line for line in helper.splitlines(keepends=True))
 helper=helper.replace('p in self.history','p in history')
 # Preserve the exact original rejection branches; only factor their entry point.
 helper='def declared_prelude_roots(prelude,history):\n'+helper+' return preludes,namespace,release_names\n'
 v=v[:start]+'  preludes,namespace,release_names=declared_prelude_roots(prelude,self.history)\n'+v[stop:]+'\n'+helper
 s[n]=v.encode()
 with use_selected(HERE/'polygon-capsule.zip',s):
  from aeris_runtime.integrated_release import compatible_plan
  s['aeris_runtime/assets/release-plan-h13.json']=canonical(compatible_plan())
 with use_selected(HERE/'polygon-capsule.zip',s):yield base,s
