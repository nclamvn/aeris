"""Successor SHORTQUAL source: fixed walker plus exact 35-lease predecessor."""
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
import hashlib,json,sys
from patch import selection as patched,AREA,REPO,BASE_PATH
old=SimpleNamespace(HERE=REPO/'planning/package13r2/runtime')
@contextmanager
def selection():
 with patched()as(base,s):
  from polygon_capsule import use_selected,canonical
  s=dict(s);oldslots=('m6201','m6202','m6203','r975','m6204','r976');newslots=('m6301','m6302','m6303','r977','m6304','r978')
  for name,raw in list(s.items()):
   if name.endswith('.py')or name in('emulator-spec.json','avd-index.ini'):
    raw=raw.replace(b'shortqual12r2',b'hosthealth14')
    for a,b in zip(oldslots,newslots):raw=raw.replace(a.encode(),b.encode())
    s[name]=raw
  for name in ('failed_owner.py','assets/failed-owner-proof.json'):s['aeris_runtime/'+name]=(AREA/'source'/name).read_bytes()
  # Decode the exact retained six-role escrow as historical evidence. Runtime
  # role/slot launch authority still derives only from the new selected plan.
  name='aeris_runtime/escrow_codec.py';raw=s[name].decode();needle="c.slots==('m6301','m6302','m6303','r977','m6304','r978')";assert raw.count(needle)==1
  raw=raw.replace(needle,"c.slots in (('m6301','m6302','m6303','r977','m6304','r978'),('m6201','m6202','m6203','r975','m6204','r976'))");s[name]=raw.encode()
  # The failed original remains in the physical census after slots change.
  s['aeris_runtime/inventory.py']+=b"\nRETAINED_ROLE_SLOTS=tuple(sorted(set(RETAINED_ROLE_SLOTS)|{'m6201'}))\nHISTORICAL_RELEASE_NAMES=tuple(dict.fromkeys((*HISTORICAL_RELEASE_NAMES,'release-runtime-shortqual12r2')))\n"
  cfg=json.loads(s['aeris_runtime/assets/integrated-release.json']);cfg.update(metadataRoot='evidence/betarc01/release-runtime-hosthealth14',profileHome='.local/betaintegrated01/betasim-runtime-hosthealth14',profileSpec='planning/hosthealth14/runtime/emulator-spec.json')
  for row,slot in zip(cfg['steps'],newslots):row.update(slot=slot,run=row['run'].replace('shortqual12r2','hosthealth14'))
  s['aeris_runtime/assets/integrated-release.json']=canonical(cfg)
  spec=json.loads(s['emulator-spec.json']);spec['prerequisites']['avdIndex']['sha256']=hashlib.sha256(s['avd-index.ini']).hexdigest();s['emulator-spec.json']=canonical(spec)
  block="""    area=repo/'planning/package13r2/runtime'
    capsule,item=read_regular(area/'polygon-capsule.zip',52*1024,immutable=True)
    require(sha(capsule)=='386b3997360e3168039dd04164035612afa26562e2cc5d771d5e972c3f532864','RETAINED_C13R2_BYTES')
    with ZipFile(BytesIO(capsule))as package:bootstrap=json.loads(package.read('manifest.json'))['bootstrap']
    charged=item.st_blocks*512
    for name,pin in bootstrap.items():
        wrapper,item=read_regular(area/name,16384,immutable=False);require(sha(wrapper)==pin,'RETAINED_C13R2_BOOTSTRAP');charged+=item.st_blocks*512
    spec,item=read_regular(area/'emulator-spec.json',65536,immutable=True);require(sha(spec)=='SPEC_PIN','RETAINED_C13R2_SPEC');charged+=item.st_blocks*512
    prefix=repo/'evidence/betarc01/reports/shortqual12r2-supervisor'
    terminal,item=read_regular(prefix.with_suffix('.terminal'),4096,immutable=False);require(sha(terminal)=='TERMINAL_PIN','C13R2_ORIGINAL_FAILURE')
    record=json.loads(terminal);require(record['rootExit']==1 and record['captureComplete']is True,'C13R2_CAPTURE_COMPLETE')
    for pid in(record['rootPID'],record['controllerPID']):
        try:os.kill(pid,0)
        except ProcessLookupError:continue
        raise ValueError('C13R2_PUBLISHER_STILL_PRESENT')
    diagnostic=sum(prefix.with_suffix('.'+n).stat().st_blocks*512 for n in('control','stdout','stderr','terminal'))
    result.append({'name':'package13r2','sha256':sha(capsule),'artifactBytes':charged,'diagnosticActualBytes':diagnostic,'spentAttempts':1,'failedOwnerRefundBytes':0})
"""
  block=block.replace('SPEC_PIN',hashlib.sha256((old.HERE/'emulator-spec.json').read_bytes()).hexdigest()).replace('TERMINAL_PIN',hashlib.sha256((REPO/'evidence/betarc01/reports/shortqual12r2-supervisor.terminal').read_bytes()).hexdigest())
  assert s['aeris_runtime/launch_namespace.py'].count(b'    return result\n')==1;s['aeris_runtime/launch_namespace.py']=s['aeris_runtime/launch_namespace.py'].replace(b'    return result\n',block.encode()+b'    return result\n')
  with use_selected(AREA/'runtime/polygon-capsule.zip',s):
   from aeris_runtime.integrated_release import compatible_plan
   s['aeris_runtime/assets/release-plan-h13.json']=canonical(compatible_plan())
  with use_selected(AREA/'runtime/polygon-capsule.zip',s):yield base,s
