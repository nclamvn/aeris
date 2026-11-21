"""Pin the final APK–host–profile tuple without changing artifacts."""
import json,os,sys
from pathlib import Path
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1];RUNTIME=AREA/'runtime-r2'
sys.path.insert(0,str(RUNTIME))
import launcher
from polygon_capsule import load_base,load,sha
os.environ.update(AERIS_REPOSITORY_ROOT=str(REPO),AERIS_CANDIDATE_DIR=str(launcher.BASE_PATH),AERIS_CANDIDATE_SHA256=launcher.BASE)
sys.path[:0]=[str(launcher.BASE_PATH/'source'),str(REPO)]
base=load_base(launcher.BASE_PATH);seal,source,_,_=load(launcher.BUNDLE,'a83f7c6983f7cf53bc44d9f5d7505489464458a968e8ee4066ea5c6e2c9c6cf2',launcher.BASE_PATH,base)
def ref(p):return{'path':str(p.relative_to(REPO)),'sha256':sha(p.read_bytes()),'bytes':p.stat().st_size}
v={'format':'aeris-one-apk-host-profile-release-lock','candidate':ref(launcher.BUNDLE),'baseCandidateSHA256':launcher.BASE,'parentCandidateSHA256':seal['parent'],'native':base['native'],'supervisor':ref(REPO/'planning/betarc01/beta-sim-integrated02-r2-supervisor.py'),'profile':ref(RUNTIME/'emulator-spec.json'),'bootstrap':{n:ref(RUNTIME/n)for n in('launcher.py','polygon_capsule.py')},'sourceSHA256':seal['resolved'],'guards':seal['guards'],'roles':seal['roles'],'publicationDeadlineNs':2000000000,'maximumVersions':3,'softwareVersionOrdinal':3,'remainingRepairVersions':0,'automaticRetry':False,'hardwareAcceptance':False}
(AREA/'release-lock-r2.json').write_text(json.dumps(v,sort_keys=True,indent=2)+'\n')
print(json.dumps({'candidate':v['candidate'],'supervisor':v['supervisor'],'profile':v['profile']},sort_keys=True))
