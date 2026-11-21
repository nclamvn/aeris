"""Isolated SDK raw-console source draft; no sealed package or actor permission."""
from pathlib import Path
from contextlib import contextmanager
import os,sys,json,hashlib
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1];HERE=AREA/'runtime';PARENT_AREA=REPO/'planning/native-e2e02';PARENT_HERE=PARENT_AREA/'runtime';PARENT='557965382eb930487daae8b3732043cc0b2e43431dab79792ae8581b17868522'
BASE_PATH=REPO/'evidence/nativejournal17/candidates/99a987c3efafb146bdd3c241787602e4b4d305ead11ce1e6a21164b9f735656d'
SLOTS=('m7201','m7202','m7203','r995','m7204','r996');ROLES=('fresh-install','sdk-first','sdk-second','native-gate','unused-maintenance','polygon')
sys.path[:0]=[str(PARENT_HERE),str(BASE_PATH/'source'),str(REPO)]
from polygon_capsule import load_base,load,use_selected,canonical

def draft_sources():
 os.environ.update(AERIS_REPOSITORY_ROOT=str(REPO),AERIS_CANDIDATE_DIR=str(BASE_PATH),AERIS_CANDIDATE_SHA256=BASE_PATH.name,PYTHONDONTWRITEBYTECODE='1')
 base=load_base(BASE_PATH);_,source,_,_=load(PARENT_HERE/'polygon-capsule.zip',PARENT,BASE_PATH,base);s=dict(source)
 for n,v in list(s.items()):
  if n.endswith('.py')or n in('aeris_runtime/assets/integrated-release.json','emulator-spec.json','avd-index.ini'):
   v=v.replace(b'native-e2e02',b'native-console03')
   for a,b in zip(('m7101','m7102','m7103','r993','m7104','r994'),SLOTS):v=v.replace(a.encode(),b.encode())
   s[n]=v
 def edit(n,a,b,count=1):
  assert s[n].count(a.encode())==count,(n,a,s[n].count(a.encode()));s[n]=s[n].replace(a.encode(),b.encode())
 s['aeris_runtime/sdk_raw_console.py']=(AREA/'sdk_raw_console.py').read_bytes()
 n='aeris_runtime/emulator.py';v=s[n].decode();a=v.index('class SDKConsoleOutput(');b=v.index('\ndef guardian_source_sha',a)
 v=v[:a]+'from .sdk_raw_console import SDKRawConsoleOutput as SDKConsoleOutput, reserve_console\n'+v[b:]
 a="console_lease=budget.reserve_lease({'child_output':500*1024+16384});env=";b="raw_reservation=reserve_console(budget,argv);console_lease=raw_reservation.metadata_lease;env=";assert v.count(a)==1;v=v.replace(a,b)
 a="maximum_each=500*1024,lease=console_lease)";assert v.count(a)==1;v=v.replace(a,"maximum_each=500*1024,lease=console_lease,reservation=raw_reservation)");s[n]=v.encode()
 n='aeris_runtime/metadata_budget.py';edit(n,"funding_owner=('child_output'if kind=='console'and self.snapshot().get('storageProfile')else", "funding_owner=('guardian'if kind=='console'and self.snapshot().get('storageProfile')else")
 edit(n,"billed='child_output'if kind=='console'else'monitor'", "billed='guardian'if kind=='console'else'monitor'")
 edit(n,"if producer.thread.ident!=threading.get_ident()and not bootstrap and self.local.member_publication[1]!=b'':raise ValueError('MEMBER_FUNDING_PARENT_SEAL_ONLY')", "raw_parent_reference=(kind=='console'and type(producer)is OwnedOutput and producer.raw_console_profile is True and producer.thread_reference is self.local.member_publication[1]and producer.done.is_set()and not producer.thread.is_alive()and producer.eof=={'stdout'}and len(producer.thread_reference)<=2048)\n  if producer.thread.ident!=threading.get_ident()and not bootstrap and self.local.member_publication[1]!=b''and not raw_parent_reference:raise ValueError('MEMBER_FUNDING_PARENT_SEAL_ONLY')")
 n='aeris_runtime/storage_profile.py';edit(n,'CONSOLE_WINDOW=516*KIB','CONSOLE_WINDOW=0;CONSOLE_METADATA_WINDOW=8*KIB')
 edit(n,"'console.txt':'child_output'","'console.txt':'guardian'")
 edit(n,"normal=sum(GUARDIAN_NORMAL_KIB[k]*KIB for k in remaining)","normal=sum(GUARDIAN_NORMAL_KIB[k]*KIB for k in remaining)+len(remaining)*CONSOLE_METADATA_WINDOW")
 n='aeris_runtime/startup_budget.py';edit(n,"peak['external_task']=49152+", "peak['guardian']+=8192\n peak['external_task']=49152+")
 n='aeris_runtime/pipeline_contract.py'
 edit(n,'guardian2MiB prefundedhealth audit+500KiBconsole/16KiBoverhead','guardian2MiB prefundedhealth audit; SDK raw original has source-held campaign raw allocation, guardian metadata reference8KiB')
 edit(n,"'sites': sites(PACKAGE_ROOT, include_source_sha=False),","'sites': sites(PACKAGE_ROOT, include_source_sha=False),\n        'sdkRawConsoleSourceContract': __import__('aeris_runtime.sdk_raw_console',fromlist=['plan']).plan(),")
 # Add one bounded reader for the new version; historical pack references retain their old branch.
 n='aeris_runtime/sdk_shutdown05.py'
 edit(n,"cap=caps[name];raw=original(path,500*1024)","cap=caps[name]\n   if cap.get('storageLayout')=='AERIS_SDK_RAW_CONSOLE_V1':\n    from .sdk_raw_console import read_console\n    raw=read_console(root,cap);need(path==root/'guardian/console.txt'and cap['producerPID']==launch['pid']and cap['parentPID']==launch['guardianPID']==physical['pid'],'RAW_CONSOLE_ORIGINAL_PROCESS');continue\n   raw=original(path,500*1024)")
 n='aeris_runtime/reconcile_h13.py';v=s.get(n)
 if v is None:v=(BASE_PATH/'source'/n).read_bytes()
 s[n]=v;edit(n,"cap=guardian['outputCapture']['stdout'];path=root/'guardian/console.txt';raw_console=logical_original(path,500*1024)","cap=guardian['outputCapture']['stdout'];path=root/'guardian/console.txt'\n if cap.get('storageLayout')=='AERIS_SDK_RAW_CONSOLE_V1':\n  from .sdk_raw_console import read_console\n  raw_console=read_console(root,cap)\n else:raw_console=logical_original(path,500*1024)")
 edit(n,"need((packed or cap.get('path')==str(path))and type(cap.get('bytes'))", "need((packed or cap.get('storageLayout')=='AERIS_SDK_RAW_CONSOLE_V1'or cap.get('path')==str(path))and type(cap.get('bytes'))")
 edit(n,"client=decode_ipc((root/'reports/hosthealth-ipc-client.bin')","if cap.get('storageLayout')=='AERIS_SDK_RAW_CONSOLE_V1':need(cap['parentPID']==launch['guardianPID']==proc['pid']and cap['producerPID']==launch['pid'],'H13_RAW_CONSOLE_ORIGINAL_PROCESS_JOIN')\n client=decode_ipc((root/'reports/hosthealth-ipc-client.bin')")

 n='aeris_runtime/raw_retention.py';edit(n,"slot, case = owner.root, owner.case", "slot, case = owner.root, owner.case\n    if owner.budget.snapshot().get('sdkRawConsole') is not None:\n        from .sdk_raw_console import read_console\n        from .member_pack import logical_original\n        guardian=json.loads(logical_original(slot/'guardian/closure.json'));cap=guardian['outputCapture']['stdout'];data=read_console(slot,cap)\n        return {'status':'CANONICAL_LIVE_RAW_ORIGINAL_RETAINED_NO_SECOND_COPY','path':cap['path'],'bytes':len(data),'sha256':sha(data),'guardianCreditBytes':0}")
 n='aeris_runtime/inventory.py';edit(n,"raw_roots,export_candidates=self._registered_domains(root) if root in owned else ((),())", "raw_roots,export_candidates=self._registered_domains(root) if root in owned else ((),())\n    from .sdk_raw_console import registered_file\n    sdk_raw=registered_file(root)if root in owned else None\n    sdk_raw_exact=set()if sdk_raw is None else{str(sdk_raw),str(sdk_raw.parent)}")
 edit(n,"if raw_prefixes and name.startswith(raw_prefixes):", "if name in sdk_raw_exact or raw_prefixes and name.startswith(raw_prefixes):")
 # Retained new artifact had no actor/slot/diagnostic use; its allocation still counts.
 n='aeris_runtime/launch_namespace.py';v=s[n].decode();assert v.count('    return result\n')==1
 block=(AREA/'retained_artifact_block.py').read_text();s[n]=v.replace('    return result\n',block+'    return result\n').encode()
 spec=json.loads(s['emulator-spec.json']);spec['prerequisites']['avdIndex']['sha256']=hashlib.sha256(s['avd-index.ini']).hexdigest();s['emulator-spec.json']=canonical(spec)
 with use_selected(HERE/'polygon-capsule.zip',s):
  from aeris_runtime.integrated_release import compatible_plan
  from aeris_runtime.sdk_raw_console import plan as raw_plan
  s['aeris_runtime/assets/sdk-raw-plans.json']=canonical([raw_plan()])
  from aeris_runtime.pipeline_contract import compact_writer_pins
  s['aeris_runtime/assets/release-plan-h13.json']=canonical(compatible_plan());s['aeris_runtime/assets/pipeline-writer-pins.json']=compact_writer_pins()
 return base,s
@contextmanager
def selection():
 base,s=draft_sources()
 with use_selected(HERE/'polygon-capsule.zip',s):yield base,s
