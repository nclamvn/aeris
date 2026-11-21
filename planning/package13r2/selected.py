from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
import sys,json,hashlib
from parent_selection import selection as parent,BASE_PATH,HERE as PARENT_HERE
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1];old=SimpleNamespace(HERE=PARENT_HERE)
@contextmanager
def selection():
 with parent()as(base,s):
  from polygon_capsule import use_selected,canonical
  s=dict(s);oldslots=('m6101','m6102','m6103','r973','m6104','r974');newslots=('m6201','m6202','m6203','r975','m6204','r976')
  for n,raw in list(s.items()):
   if n.endswith('.py')or n in('emulator-spec.json','avd-index.ini'):
    raw=raw.replace(b'shortqual12',b'shortqual12r2')
    for a,b in zip(oldslots,newslots):raw=raw.replace(a.encode(),b.encode())
    s[n]=raw
  cfg=json.loads(s['aeris_runtime/assets/integrated-release.json']);cfg.update(metadataRoot='evidence/betarc01/release-runtime-shortqual12r2',profileHome='.local/betaintegrated01/betasim-runtime-shortqual12r2',profileSpec='planning/package13r2/runtime/emulator-spec.json')
  for row,slot in zip(cfg['steps'],newslots):row.update(slot=slot,run=row['run'].replace('shortqual12','shortqual12r2'))
  s['aeris_runtime/assets/integrated-release.json']=canonical(cfg)
  spec=json.loads(s['emulator-spec.json']);spec['prerequisites']['avdIndex']['sha256']=hashlib.sha256(s['avd-index.ini']).hexdigest();s['emulator-spec.json']=canonical(spec)
  terminal=REPO/'evidence/betarc01/reports/package13r1-supervisor.terminal';capture=json.loads(terminal.read_text());assert capture['rootExit']==1 and capture['captureComplete']
  assert not(REPO/'evidence/betarc01/m6101').exists()and not(REPO/'evidence/betarc01/reports/shortqual12-ownership').exists()
  block="""    area=repo/'planning/package13r1/runtime'
    capsule,item=read_regular(area/'polygon-capsule.zip',52*1024,immutable=True)
    require(sha(capsule)=='e1bc634004553431d7e5d45a5ebfde53669cc16838ecd23eb167ef40156cab43','RETAINED_C13R1_BYTES')
    with ZipFile(BytesIO(capsule))as package:bootstrap=json.loads(package.read('manifest.json'))['bootstrap']
    charged=item.st_blocks*512
    for name,pin in bootstrap.items():
        wrapper,item=read_regular(area/name,16384,immutable=False);require(sha(wrapper)==pin,'RETAINED_C13R1_BOOTSTRAP');charged+=item.st_blocks*512
    spec,item=read_regular(area/'emulator-spec.json',65536,immutable=True);require(sha(spec)=='SPEC_PIN','RETAINED_C13R1_SPEC');charged+=item.st_blocks*512
    prefix=repo/'evidence/betarc01/reports/package13r1-supervisor'
    terminal,item=read_regular(prefix.with_suffix('.terminal'),4096,immutable=False);require(sha(terminal)=='TERMINAL_PIN','C13R1_ORIGINAL_FAILURE')
    record=json.loads(terminal);require(record['rootExit']==1 and record['captureComplete']is True,'C13R1_CAPTURE_COMPLETE')
    for pid in(record['rootPID'],record['controllerPID']):
        try:os.kill(pid,0)
        except ProcessLookupError:continue
        raise ValueError('C13R1_PUBLISHER_STILL_PRESENT')
    diagnostic=sum(prefix.with_suffix('.'+n).stat().st_blocks*512 for n in('control','stdout','stderr','terminal'))
    result.append({'name':'package13r1','sha256':sha(capsule),'artifactBytes':charged,'diagnosticActualBytes':diagnostic,'spentAttempts':1,'failedOwnerRefundBytes':0})
"""
  block=block.replace('SPEC_PIN',hashlib.sha256((PARENT_HERE/'emulator-spec.json').read_bytes()).hexdigest()).replace('TERMINAL_PIN',hashlib.sha256(terminal.read_bytes()).hexdigest())
  assert s['aeris_runtime/launch_namespace.py'].count(b'    return result\n')==1
  s['aeris_runtime/launch_namespace.py']=s['aeris_runtime/launch_namespace.py'].replace(b'    return result\n',block.encode()+b'    return result\n')
  with use_selected(AREA/'runtime/polygon-capsule.zip',s):
   from aeris_runtime.integrated_release import compatible_plan
   s['aeris_runtime/assets/release-plan-h13.json']=canonical(compatible_plan())
  with use_selected(AREA/'runtime/polygon-capsule.zip',s):yield base,s
