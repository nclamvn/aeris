"""One synchronized successor; preserve the refused HOSTHEALTH14 transaction."""
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
import hashlib,json
from parent_selection import selection as parent,BASE_PATH
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1];old=SimpleNamespace(HERE=REPO/'planning/nativecockpit15/runtime')
@contextmanager
def selection():
 with parent()as(base,s):
  from polygon_capsule import use_selected,canonical
  s=dict(s);before=('m6401','m6402','m6403','r979','m6404','r980');after=('m6501','m6502','m6503','r981','m6504','r982')
  for name,raw in list(s.items()):
   if name.endswith('.py')or name in('emulator-spec.json','avd-index.ini'):
    raw=raw.replace(b'nativecockpit15',b'nativecockpit15r1')
    for a,b in zip(before,after):raw=raw.replace(a.encode(),b.encode())
    s[name]=raw
  cfg=json.loads(s['aeris_runtime/assets/integrated-release.json']);cfg.update(metadataRoot='evidence/betarc01/release-runtime-nativecockpit15r1',profileHome='.local/betaintegrated01/betasim-runtime-nativecockpit15r1',profileSpec='planning/nativecockpit15r1/runtime/emulator-spec.json')
  for row,slot in zip(cfg['steps'],after):row.update(slot=slot,run=row['run'].replace('nativecockpit15','nativecockpit15r1'))
  s['aeris_runtime/assets/integrated-release.json']=canonical(cfg)
  spec=json.loads(s['emulator-spec.json']);spec['prerequisites']['avdIndex']['sha256']=hashlib.sha256(s['avd-index.ini']).hexdigest();s['emulator-spec.json']=canonical(spec)
  terminal=REPO/'evidence/betarc01/reports/nativecockpit15-supervisor.terminal';t=json.loads(terminal.read_text());assert t['rootExit']==1 and t['captureComplete']and not(REPO/'evidence/betarc01/m6401').exists()and not(REPO/'evidence/betarc01/reports/nativecockpit15-ownership').exists()
  block="""    area=repo/'planning/nativecockpit15/runtime'
    capsule,item=read_regular(area/'polygon-capsule.zip',52*1024,immutable=True)
    require(sha(capsule)=='50fb47c185b442eaefa1255a799fb6e2a422142568cdf19ff4f4f80abf05dcc1','RETAINED_N15_BYTES')
    with ZipFile(BytesIO(capsule))as package:bootstrap=json.loads(package.read('manifest.json'))['bootstrap']
    charged=item.st_blocks*512
    for name,pin in bootstrap.items():
        wrapper,item=read_regular(area/name,16384,immutable=False);require(sha(wrapper)==pin,'RETAINED_N15_BOOTSTRAP');charged+=item.st_blocks*512
    spec,item=read_regular(area/'emulator-spec.json',65536,immutable=True);require(sha(spec)=='SPEC_PIN','RETAINED_N15_SPEC');charged+=item.st_blocks*512
    prefix=repo/'evidence/betarc01/reports/nativecockpit15-supervisor'
    terminal,item=read_regular(prefix.with_suffix('.terminal'),4096,immutable=False);require(sha(terminal)=='TERMINAL_PIN','N15_ORIGINAL_FAILURE')
    record=json.loads(terminal);require(record['rootExit']==1 and record['captureComplete']is True,'N15_CAPTURE_COMPLETE')
    for pid in(record['rootPID'],record['controllerPID']):
        try:os.kill(pid,0)
        except ProcessLookupError:continue
        raise ValueError('N15_PUBLISHER_STILL_PRESENT')
    require(not(repo/'evidence/betarc01/m6401').exists()and not(repo/'evidence/betarc01/reports/nativecockpit15-ownership').exists(),'N15_PRE_SLOT_NO_NEW_OWNER')
    diagnostic=sum(prefix.with_suffix('.'+n).stat().st_blocks*512 for n in('control','stdout','stderr','terminal'))
    result.append({'name':'nativecockpit15','sha256':sha(capsule),'artifactBytes':charged,'diagnosticActualBytes':diagnostic,'spentAttempts':1,'failedOwnerRefundBytes':0})
"""
  block=block.replace('SPEC_PIN',hashlib.sha256((old.HERE/'emulator-spec.json').read_bytes()).hexdigest()).replace('TERMINAL_PIN',hashlib.sha256(terminal.read_bytes()).hexdigest())
  n='aeris_runtime/launch_namespace.py';assert s[n].count(b'    return result\n')==1;s[n]=s[n].replace(b'    return result\n',block.encode()+b'    return result\n')
  with use_selected(AREA/'runtime/polygon-capsule.zip',s):
   from aeris_runtime.integrated_release import compatible_plan
   s['aeris_runtime/assets/release-plan-h13.json']=canonical(compatible_plan())
  with use_selected(AREA/'runtime/polygon-capsule.zip',s):yield base,s
