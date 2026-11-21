"""New source namespace with a single explicit current-host binding."""
from pathlib import Path
from contextlib import contextmanager
from types import SimpleNamespace
import hashlib,importlib.util,json,os,sys,re
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1];HERE=AREA/'runtime'
BASE_PATH=REPO/'evidence/nativejournal17/candidates/99a987c3efafb146bdd3c241787602e4b4d305ead11ce1e6a21164b9f735656d'
old=SimpleNamespace(HERE=REPO/'planning/nativecockpit15r1/runtime')
sys.path[:0]=[str(HERE),str(BASE_PATH/'source'),str(REPO)]
os.environ.update(AERIS_REPOSITORY_ROOT=str(REPO),AERIS_CANDIDATE_DIR=str(BASE_PATH),AERIS_CANDIDATE_SHA256=BASE_PATH.name,PYTHONDONTWRITEBYTECODE='1')
import launcher
from polygon_capsule import use_selected,canonical

@contextmanager
def selection():
 base=launcher.current_base(BASE_PATH)
 spec=importlib.util.spec_from_file_location('retained_native15r1_capsule',old.HERE/'polygon_capsule.py');parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
 _,s,_,_=parent.load(old.HERE/'polygon-capsule.zip','088065d8fc71caf9340a91031318475323e81f657eba38cb83933b874bbc0a0b',BASE_PATH,base);s=dict(s)
 previous=('m6501','m6502','m6503','r981','m6504','r982');slots=('m6601','m6602','m6603','r983','m6604','r984')
 for name,raw in list(s.items()):
  if name.endswith('.py')or name in ('emulator-spec.json','avd-index.ini'):
   raw=raw.replace(b'nativecockpit15r1',b'native-e2e01')
   for a,b in zip(previous,slots):raw=raw.replace(a.encode(),b.encode())
   text=raw.decode()
   # Host allocation APIs have a new explicit observer, preserving the frozen
   # validator and its globals. Other candidate functions retain their source.
   lines=text.splitlines(keepends=True);out=[]
   for line in lines:
    out.append(line)
    if re.search(r'from (?:\.candidate|aeris_runtime.candidate) import .*\ballocated_artifact_union\b',line):out.append(line[:len(line)-len(line.lstrip())]+'from launcher import current_artifact_union as allocated_artifact_union\n')
   raw=''.join(out).encode()
   s[name]=raw
 n='aeris_runtime/inventory.py';s[n]+=b'\nfrom launcher import current_charge as artifact_charged_bytes\n'
 # A terminal proven older than this kernel boot cannot name a surviving actor.
 n='aeris_runtime/launch_namespace.py';t=s[n].decode()
 before="        try:os.kill(pid,0)\n        except ProcessLookupError:continue\n        raise ValueError("
 after="        if _closed_before_current_boot(prefix,terminal):continue\n        try:os.kill(pid,0)\n        except ProcessLookupError:continue\n        raise ValueError("
 assert t.count(before)==4;t=t.replace(before,after)
 t+=r"""
def _closed_before_current_boot(prefix,original):
    import re,subprocess
    from launcher import host_receipt
    from polygon_capsule import read_regular,need as require
    host_receipt()
    raw,item=read_regular(prefix.with_suffix('.terminal'),4096,immutable=False)
    require(raw==original,'CLOSED_TERMINAL_RECHECK')
    boot=subprocess.check_output(['/usr/sbin/sysctl','-n','kern.boottime'],text=True,timeout=2)
    fields=re.fullmatch(r'\{ sec = (\d+), usec = (\d+) \}.*',boot.strip())
    require(fields is not None,'CURRENT_KERNEL_BOOT_TIME')
    boundary=int(fields[1])*10**9+int(fields[2])*1000
    return 0<item.st_mtime_ns<boundary
"""
 s[n]=t.encode()
 n='aeris_runtime/failed_owner.py';t=s[n].decode();needle="records[:4]==asset['locks']";assert t.count(needle)==1;t=t.replace(needle,"records[:4]==__import__('launcher').current_locks(asset['locks'])");s[n]=t.encode()
 n='aeris_runtime/admission_supervisor.py';t=s[n].decode();needle="identities[:4] == assets['locks']";assert t.count(needle)==1;t=t.replace(needle,"identities[:4] == __import__('launcher').current_locks(assets['locks'])");s[n]=t.encode()
 cfg_raw=s['aeris_runtime/assets/integrated-release.json'].replace(b'nativecockpit15r1',b'native-e2e01')
 for a,b in zip(previous,slots):cfg_raw=cfg_raw.replace(a.encode(),b.encode())
 cfg=json.loads(cfg_raw);cfg.update(metadataRoot='evidence/betarc01/release-runtime-native-e2e01',profileHome='.local/betaintegrated01/betasim-runtime-native-e2e01',profileSpec='planning/native-e2e01/runtime/emulator-spec.json')
 s['aeris_runtime/assets/integrated-release.json']=canonical(cfg)
 spec=json.loads(s['emulator-spec.json']);spec['prerequisites']['avdIndex']['sha256']=hashlib.sha256(s['avd-index.ini']).hexdigest();s['emulator-spec.json']=canonical(spec)
 block="""    area=repo/'planning/nativecockpit15r1/runtime'
    capsule,item=read_regular(area/'polygon-capsule.zip',52*1024,immutable=True)
    require(sha(capsule)=='088065d8fc71caf9340a91031318475323e81f657eba38cb83933b874bbc0a0b','RETAINED_N15R1_BYTES')
    with ZipFile(BytesIO(capsule))as package:bootstrap=json.loads(package.read('manifest.json'))['bootstrap']
    charged=item.st_blocks*512
    for name,pin in bootstrap.items():
        wrapper,item=read_regular(area/name,16384,immutable=False);require(sha(wrapper)==pin,'RETAINED_N15R1_BOOTSTRAP');charged+=item.st_blocks*512
    spec,item=read_regular(area/'emulator-spec.json',65536,immutable=True);require(sha(spec)=='SPEC_PIN','RETAINED_N15R1_SPEC');charged+=item.st_blocks*512
    require(not(repo/'evidence/betarc01/m6501').exists()and not(repo/'evidence/betarc01/reports/nativecockpit15r1-ownership').exists(),'N15R1_UNATTEMPTED')
    result.append({'name':'nativecockpit15r1','sha256':sha(capsule),'artifactBytes':charged,'diagnosticActualBytes':0,'spentAttempts':0,'failedOwnerRefundBytes':0})
""".replace('SPEC_PIN',hashlib.sha256((old.HERE/'emulator-spec.json').read_bytes()).hexdigest())
 n='aeris_runtime/launch_namespace.py';assert s[n].count(b'    return result\n')==1;s[n]=s[n].replace(b'    return result\n',block.encode()+b'    return result\n')
 with use_selected(HERE/'polygon-capsule.zip',s):
  from aeris_runtime.integrated_release import compatible_plan
  s['aeris_runtime/assets/release-plan-h13.json']=canonical(compatible_plan())
 with use_selected(HERE/'polygon-capsule.zip',s):yield base,s
