"""Direct sealed predecessor, one causal writer-scan optimization."""
from pathlib import Path
from contextlib import contextmanager
from types import SimpleNamespace
import hashlib,importlib.util,json,os,sys
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1];HERE=AREA/'runtime'
BASE_PATH=REPO/'evidence/nativejournal17/candidates/99a987c3efafb146bdd3c241787602e4b4d305ead11ce1e6a21164b9f735656d'
old=SimpleNamespace(HERE=REPO/'planning/native-e2e01r1/runtime')
sys.path[:0]=[str(HERE),str(BASE_PATH/'source'),str(REPO)]
os.environ.update(AERIS_REPOSITORY_ROOT=str(REPO),AERIS_CANDIDATE_DIR=str(BASE_PATH),AERIS_CANDIDATE_SHA256=BASE_PATH.name,PYTHONDONTWRITEBYTECODE='1')
import launcher
from polygon_capsule import use_selected,canonical
@contextmanager
def selection():
 base=launcher.current_base(BASE_PATH)
 spec=importlib.util.spec_from_file_location('retained_native_e2e_loader',old.HERE/'polygon_capsule.py');prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
 _,s,_,_=prior.load(old.HERE/'polygon-capsule.zip','3700fffa8d024097de492b705bf26734c9849b6ec20c5a721a369456be8cea9e',BASE_PATH,base);s=dict(s)
 for n,raw in list(s.items()):
  if n.endswith('.py')or n in ('aeris_runtime/assets/integrated-release.json','emulator-spec.json','avd-index.ini'):
   raw=raw.replace(b'native-e2e01r1',b'native-e2e01r2')
   for a,b in zip(('m6701','m6702','m6703','r985','m6704','r986'),('m6801','m6802','m6803','r987','m6804','r988')):raw=raw.replace(a.encode(),b.encode())
   s[n]=raw
 spec=json.loads(s['emulator-spec.json']);spec['prerequisites']['avdIndex']['sha256']=hashlib.sha256(s['avd-index.ini']).hexdigest();s['emulator-spec.json']=canonical(spec)
 block="""    area=repo/'planning/native-e2e01r1/runtime'
    capsule,item=read_regular(area/'polygon-capsule.zip',52*1024,immutable=True)
    require(sha(capsule)=='3700fffa8d024097de492b705bf26734c9849b6ec20c5a721a369456be8cea9e','RETAINED_NATIVE_E2E01_BYTES')
    with ZipFile(BytesIO(capsule))as package:bootstrap=json.loads(package.read('manifest.json'))['bootstrap']
    charged=item.st_blocks*512
    for name,pin in bootstrap.items():
        wrapper,item=read_regular(area/name,16384,immutable=False);require(sha(wrapper)==pin,'RETAINED_NATIVE_E2E01_BOOTSTRAP');charged+=item.st_blocks*512
    spec,item=read_regular(area/'emulator-spec.json',65536,immutable=True);require(sha(spec)=='f1b3247178ad5221869ba0e9c44a893418da56b3276cebae95db8015369b0f13','RETAINED_NATIVE_E2E01_SPEC');charged+=item.st_blocks*512
    require(not(repo/'evidence/betarc01/m6701').exists()and not(repo/'evidence/betarc01/reports/native-e2e01r1-ownership').exists(),'NATIVE_E2E01_PREFLIGHT_ONLY')
    result.append({'name':'native-e2e01r1','sha256':sha(capsule),'artifactBytes':charged,'diagnosticActualBytes':0,'spentAttempts':0,'failedOwnerRefundBytes':0})
"""
 n='aeris_runtime/launch_namespace.py';assert s[n].count(b'    return result\n')==1;s[n]=s[n].replace(b'    return result\n',block.encode()+b'    return result\n')
 # Extend the approved host epoch contract to every historical PID validator.
 for name in ('failed_owner.py','failed_owner_previous.py'):
  n='aeris_runtime/'+name;v=s[n].decode();pattern='  try:os.kill(pid,0)';count=3 if name=='failed_owner.py'else 1;assert v.count(pattern)==count
  v=v+'\nfrom polygon_capsule import prior_boot_source\n'
  v=v.replace(pattern,"  if prior_boot_source(pid,repo/p['ledgerPath'],p['failedLedgerSHA256']):continue\n"+pattern);s[n]=v.encode()
 n='aeris_runtime/admission_supervisor.py';v=s[n].decode();pattern='        try:\n            os.kill(pid, 0)';assert v.count(pattern)==1
 v=v+'\nfrom polygon_capsule import prior_boot_source\n';v=v.replace(pattern,"        if prior_boot_source(pid,case/'metadata-budget/metadata-ledger.json',scope.LEDGER_SHA):continue\n"+pattern);s[n]=v.encode()
 n='aeris_runtime/handoff_registry.py';v=s[n].decode();pattern='        try: os.kill(pid, 0)';assert v.count(pattern)==1
 v=v+'\nfrom polygon_capsule import prior_boot_source\n';v=v.replace(pattern,"        if prior_boot_source(pid,home/PRIOR_BUDGET/'metadata-ledger.json',LEDGER_SHA):continue\n"+pattern);v=v.replace('Presence is conservative refusal even if the PID has been reused. No PID','Current-boot presence remains conservative refusal. No PID');s[n]=v.encode()
 n='aeris_runtime/inventory.py';v=s[n].decode();pattern='  try:os.kill(int(pid),0)';assert v.count(pattern)==1
 v=v+'\nfrom polygon_capsule import prior_boot_source\n';v=v.replace(pattern,"  if prior_boot_source(int(pid),repo/held['finalReport']['path'],held['finalReport']['sha256']):continue\n"+pattern);s[n]=v.encode()
 n='aeris_runtime/launch_namespace.py';v=s[n].decode();at=v.index('def _closed_before_current_boot(prefix,original):')
 v=v[:at]+"def _closed_before_current_boot(prefix,original):\n    import json\n    from polygon_capsule import prior_boot_source,sha\n    return prior_boot_source(json.loads(original)['rootPID'],prefix.with_suffix('.terminal'),sha(original))\n"
 s[n]=v.encode()
 with use_selected(HERE/'polygon-capsule.zip',s):
  from aeris_runtime.integrated_release import compatible_plan
  s['aeris_runtime/assets/release-plan-h13.json']=canonical(compatible_plan())
 with use_selected(HERE/'polygon-capsule.zip',s):yield base,s
