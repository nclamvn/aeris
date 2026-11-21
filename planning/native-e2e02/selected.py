"""Unsealed successor source draft; no artifact publication or actor authority."""
from pathlib import Path
from contextlib import contextmanager
import sys,json,hashlib,importlib.util,os
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1];HERE=AREA/'runtime'
PARENT_AREA=REPO/'planning/native-e2e01r4';PARENT_HERE=PARENT_AREA/'runtime'
PARENT='e23325f97829dc4905fce3f7f60d4a6b20fcb32083ea1b9e0367f3e3afa85e69'
BASE_PATH=REPO/'evidence/nativejournal17/candidates/99a987c3efafb146bdd3c241787602e4b4d305ead11ce1e6a21164b9f735656d'
SLOTS=('m7101','m7102','m7103','r993','m7104','r994')
ROLES=('fresh-install','sdk-first','sdk-second','native-gate','unused-maintenance','polygon')
sys.path[:0]=[str(PARENT_HERE),str(BASE_PATH/'source'),str(REPO)]
from polygon_capsule import load_base,load,use_selected,canonical

def draft_sources():
 os.environ.update(AERIS_REPOSITORY_ROOT=str(REPO),AERIS_CANDIDATE_DIR=str(BASE_PATH),AERIS_CANDIDATE_SHA256=BASE_PATH.name,PYTHONDONTWRITEBYTECODE='1')
 base=load_base(BASE_PATH);_,source,_,_=load(PARENT_HERE/'polygon-capsule.zip',PARENT,BASE_PATH,base);s=dict(source)
 # Only current executable role configuration and modules are renamed. Retained JSON evidence is untouched.
 for n,v in list(s.items()):
  if n.endswith('.py')or n in('aeris_runtime/assets/integrated-release.json','emulator-spec.json','avd-index.ini'):
   v=v.replace(b'native-e2e01r4',b'native-e2e02')
   for a,b in zip(('m7001','m7002','m7003','r991','m7004','r992'),SLOTS):v=v.replace(a.encode(),b.encode())
   # R4 actually used the R3 profile; its failure consumed that namespace.
   v=v.replace(b'.local/betaintegrated01/betasim-runtime-native-e2e01r3',b'.local/betaintegrated01/betasim-runtime-native-e2e02')
   s[n]=v
 spec=json.loads(s['emulator-spec.json']);spec['prerequisites']['avdIndex']['sha256']=hashlib.sha256(s['avd-index.ini']).hexdigest();s['emulator-spec.json']=canonical(spec)
 n='aeris_runtime/fresh_transport.py';v=s[n].decode();old="def candidate_apk(owner):\n    return owner.candidate.parent/owner.digest/'native.apk'\n";assert v.count(old)==1
 helper=(AREA/'candidate_assets.py').read_text();helper=helper[helper.index('def candidate_apk(owner):'):]
 v=v.replace(old,helper);assert v.count('candidate_apk(self.owner)')==v.count('apk=candidate_apk(owner)')==1;s[n]=v.encode()
 chain=json.loads((AREA/'failure-chain.json').read_text());s['aeris_runtime/assets/native-failure-chain.json']=canonical(chain)
 s['aeris_runtime/assets/native-failure-proof.json']=canonical(chain[-1]['proof']);s['aeris_runtime/assets/native-failure-plan.json']=canonical(chain[-1]['plan'])
 n='aeris_runtime/failed_owner.py';v=s[n].decode();at=v.index('\ndef proof():\n return json.loads(__loader__.asset(\'aeris_runtime/assets/native-failure-proof.json\'))');v=v[:at]+'\n'+(AREA/'retained_failures.py').read_text();s[n]=v.encode()
 n='aeris_runtime/inventory.py';v=s[n].decode();old="failed=failed_proof();failed_slot=failed['slot'];need(failed_slot=='m6801'and failed['ledgerPath']=='evidence/betarc01/'+failed_slot+'/metadata-budget/metadata-ledger.json'and failed['refundBytes']==0,'DECLARED_RETAINED_CURRENT_FAILURE')"
 new="from .failed_owner import failure_chain\n failures=[r['proof']for r in failure_chain()];failed_slots=tuple(p['slot']for p in failures);need(failed_slots==('m6801','m7001')and all(p['ledgerPath']=='evidence/betarc01/'+p['slot']+'/metadata-budget/metadata-ledger.json'and p['refundBytes']==0 for p in failures),'DECLARED_RETAINED_CURRENT_FAILURE')"
 assert v.count(old)==1;v=v.replace(old,new).replace("'retainedCurrentFailureSlots':(failed_slot,)","'retainedCurrentFailureSlots':failed_slots")
 pos=v.index('\n',v.index('HISTORICAL_RELEASE_NAMES='));v=v[:pos]+"\nHISTORICAL_RELEASE_NAMES=(*HISTORICAL_RELEASE_NAMES,'release-runtime-native-e2e01r4')\n"+v[pos:];s[n]=v.encode()
 n='aeris_runtime/escrow_codec.py';v=s[n].decode();needle="('m6801','m6802','m6803','r987','m6804','r988')";assert v.count(needle)==1;v=v.replace(needle,needle+",('m7001','m7002','m7003','r991','m7004','r992')");s[n]=v.encode()
 n='aeris_runtime/launch_namespace.py';v=s[n].decode();assert v.count('    return result\n')==1
 block=(AREA/'retained_artifact_block.py').read_text();s[n]=v.replace('    return result\n',block+'    return result\n').encode()
 with use_selected(HERE/'polygon-capsule.zip',s):
  from aeris_runtime.integrated_release import compatible_plan
  from aeris_runtime.pipeline_contract import compact_writer_pins
  s['aeris_runtime/assets/release-plan-h13.json']=canonical(compatible_plan());s['aeris_runtime/assets/pipeline-writer-pins.json']=compact_writer_pins()
 return base,s

@contextmanager
def selection():
 base,s=draft_sources()
 with use_selected(HERE/'polygon-capsule.zip',s):yield base,s
