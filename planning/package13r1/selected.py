from contextlib import contextmanager
from pathlib import Path
import sys,json
from types import SimpleNamespace
from parent_selection import selection as parent,BASE_PATH,HERE as PARENT_HERE
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1];old=SimpleNamespace(HERE=PARENT_HERE)
@contextmanager
def selection():
 with parent()as(base,s):
  from polygon_capsule import use_selected,canonical
  s=dict(s);name='aeris_runtime/metadata_campaign.py';text=s[name].decode();assert text.count('range(31)')==2 and text.count('min(at,14)')==1
  text=text.replace('range(31)','range(2*len(context.roles)+1)').replace('min(at,14)','min(at,len(context.roles)-1)');s[name]=text.encode()
  cfg=json.loads(s['aeris_runtime/assets/integrated-release.json']);cfg['profileSpec']='planning/package13r1/runtime/emulator-spec.json';s['aeris_runtime/assets/integrated-release.json']=canonical(cfg)
  block="""    area=repo/'planning/package13/runtime'
    capsule,item=read_regular(area/'polygon-capsule.zip',52*1024,immutable=True)
    require(sha(capsule)=='507034f9d9e79130364bcf729da0333bca13c7603191ec4be2af78937b96e102','RETAINED_C13_BYTES')
    with ZipFile(BytesIO(capsule))as package:bootstrap=json.loads(package.read('manifest.json'))['bootstrap']
    charged=item.st_blocks*512
    for name,pin in bootstrap.items():
        wrapper,item=read_regular(area/name,16384,immutable=False);require(sha(wrapper)==pin,'RETAINED_C13_BOOTSTRAP');charged+=item.st_blocks*512
    spec,item=read_regular(area/'emulator-spec.json',65536,immutable=True);require(sha(spec)==bootstrap_spec_sha,'RETAINED_C13_SPEC')
    charged+=item.st_blocks*512
    result.append({'name':'package13','sha256':sha(capsule),'artifactBytes':charged,'diagnosticActualBytes':0,'spentAttempts':0,'failedOwnerRefundBytes':0})
"""
  block=block.replace('bootstrap_spec_sha',repr(__import__('hashlib').sha256((PARENT_HERE/'emulator-spec.json').read_bytes()).hexdigest()))
  assert s['aeris_runtime/launch_namespace.py'].count(b'    return result\n')==1
  s['aeris_runtime/launch_namespace.py']=s['aeris_runtime/launch_namespace.py'].replace(b'    return result\n',block.encode()+b'    return result\n')
  with use_selected(AREA/'runtime/polygon-capsule.zip',s):yield base,s
