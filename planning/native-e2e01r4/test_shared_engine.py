"""Digest-bound implementation reuse, real physical accounting, no actors."""
import hashlib,json,os
from pathlib import Path
from sealed_selection import AREA,HERE,selection
with selection()as(base,s):
 import launcher
 a=(HERE/'launcher.py').stat();b=(HERE/'polygon_capsule.py').stat()
 assert(a.st_dev,a.st_ino)==(b.st_dev,b.st_ino)and launcher._engine_bootstrap_charge()==a.st_blocks*512
 assert launcher._engine_spec_charge()==0
 spec=HERE/'emulator-spec.json';old=AREA.parent/'native-e2e01r3/runtime/emulator-spec.json';x=spec.stat();y=old.stat();assert(x.st_dev,x.st_ino)==(y.st_dev,y.st_ino)and spec.read_bytes()==old.read_bytes()
 source=(HERE/'launcher.py').read_text();engine=json.loads((AREA/'engine-contract.json').read_text());parentpin=engine['records']['launcher.py']['parentSHA256'];effective=engine['records']['launcher.py']['effectiveSHA256']
 for label,pin in(('parent',parentpin),('effective',effective)):
  altered=source.replace(pin,'0'*64);assert altered!=source
  try:exec(compile(altered,str(HERE/'launcher.py'),'exec',dont_inherit=True),{'__file__':str(HERE/'launcher.py'),'__name__':'damaged_source_only_test'})
  except ValueError as e:assert 'ENGINE_SOURCE_SHA_OR_DRIFT'in str(e)or'ENGINE_EFFECTIVE_SOURCE_SHA'in str(e)
  else:raise AssertionError('wrong engine pin accepted')
 cfg=json.loads(s['aeris_runtime/assets/integrated-release.json']);profile=AREA.parents[1]/cfg['profileHome'];assert not profile.exists()
 result={'status':'PASS_SHARED_PINNED_ENGINE_AND_UNUSED_PROFILE_NO_AUTHORITY','bootstrapOneActualInodeChargedOnce':True,'bootstrapPhysicalBytes':launcher._engine_bootstrap_charge(),'specAdditionalPhysicalBytes':0,'wrongParentAndEffectivePinRefused':True,'profileExists':False,'profileReuse':'UNUSED_ONLY_REQUIRES_FRESH_ABSENCE_AT_ADMISSION','frozenParentFilesEdited':False,'guardLimitsChanged':False,'actorsStarted':False}
 (AREA/'shared-engine-mock.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
