"""One synchronized successor; preserve the refused HOSTHEALTH14 transaction."""
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
import hashlib,json
from parent_selection import selection as parent,BASE_PATH
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1];old=SimpleNamespace(HERE=REPO/'planning/hosthealth14/runtime')
@contextmanager
def selection():
 with parent()as(base,s):
  from polygon_capsule import use_selected,canonical
  s=dict(s);before=('m6301','m6302','m6303','r977','m6304','r978');after=('m6401','m6402','m6403','r979','m6404','r980')
  for name,raw in list(s.items()):
   if name.endswith('.py')or name in('emulator-spec.json','avd-index.ini'):
    raw=raw.replace(b'hosthealth14',b'nativecockpit15')
    for a,b in zip(before,after):raw=raw.replace(a.encode(),b.encode())
    s[name]=raw
  cfg=json.loads(s['aeris_runtime/assets/integrated-release.json']);cfg.update(metadataRoot='evidence/betarc01/release-runtime-nativecockpit15',profileHome='.local/betaintegrated01/betasim-runtime-nativecockpit15',profileSpec='planning/nativecockpit15/runtime/emulator-spec.json')
  for row,slot in zip(cfg['steps'],after):row.update(slot=slot,run=row['run'].replace('hosthealth14','nativecockpit15'))
  s['aeris_runtime/assets/integrated-release.json']=canonical(cfg)
  spec=json.loads(s['emulator-spec.json']);spec['prerequisites']['avdIndex']['sha256']=hashlib.sha256(s['avd-index.ini']).hexdigest();s['emulator-spec.json']=canonical(spec)
  terminal=REPO/'evidence/betarc01/reports/hosthealth14-supervisor.terminal';t=json.loads(terminal.read_text());assert t['rootExit']==1 and t['captureComplete']and not(REPO/'evidence/betarc01/m6301').exists()and not(REPO/'evidence/betarc01/reports/hosthealth14-ownership').exists()
  block="""    area=repo/'planning/hosthealth14/runtime'
    capsule,item=read_regular(area/'polygon-capsule.zip',52*1024,immutable=True)
    require(sha(capsule)=='3f95b917e41cf0d267d4e6ccda3f795de0cfdd8670fafd9a7144892ee2ba0067','RETAINED_H14_BYTES')
    with ZipFile(BytesIO(capsule))as package:bootstrap=json.loads(package.read('manifest.json'))['bootstrap']
    charged=item.st_blocks*512
    for name,pin in bootstrap.items():
        wrapper,item=read_regular(area/name,16384,immutable=False);require(sha(wrapper)==pin,'RETAINED_H14_BOOTSTRAP');charged+=item.st_blocks*512
    spec,item=read_regular(area/'emulator-spec.json',65536,immutable=True);require(sha(spec)=='SPEC_PIN','RETAINED_H14_SPEC');charged+=item.st_blocks*512
    prefix=repo/'evidence/betarc01/reports/hosthealth14-supervisor'
    terminal,item=read_regular(prefix.with_suffix('.terminal'),4096,immutable=False);require(sha(terminal)=='TERMINAL_PIN','H14_ORIGINAL_FAILURE')
    record=json.loads(terminal);require(record['rootExit']==1 and record['captureComplete']is True,'H14_CAPTURE_COMPLETE')
    for pid in(record['rootPID'],record['controllerPID']):
        try:os.kill(pid,0)
        except ProcessLookupError:continue
        raise ValueError('H14_PUBLISHER_STILL_PRESENT')
    require(not(repo/'evidence/betarc01/m6301').exists()and not(repo/'evidence/betarc01/reports/hosthealth14-ownership').exists(),'H14_PRE_SLOT_NO_NEW_OWNER')
    diagnostic=sum(prefix.with_suffix('.'+n).stat().st_blocks*512 for n in('control','stdout','stderr','terminal'))
    result.append({'name':'hosthealth14','sha256':sha(capsule),'artifactBytes':charged,'diagnosticActualBytes':diagnostic,'spentAttempts':1,'failedOwnerRefundBytes':0})
"""
  block=block.replace('SPEC_PIN',hashlib.sha256((old.HERE/'emulator-spec.json').read_bytes()).hexdigest()).replace('TERMINAL_PIN',hashlib.sha256(terminal.read_bytes()).hexdigest())
  n='aeris_runtime/launch_namespace.py';assert s[n].count(b'    return result\n')==1;s[n]=s[n].replace(b'    return result\n',block.encode()+b'    return result\n')
  with use_selected(AREA/'runtime/polygon-capsule.zip',s):
   from aeris_runtime.integrated_release import compatible_plan
   s['aeris_runtime/assets/release-plan-h13.json']=canonical(compatible_plan())
  with use_selected(AREA/'runtime/polygon-capsule.zip',s):yield base,s
