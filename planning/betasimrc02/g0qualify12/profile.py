"""Create only clean config/index after full admission; never copy/wipe userdata."""
from pathlib import Path
import hashlib,json,os
from .admission import ROOT,assess
from .bootstrap.avd_gate import expected_config,expected_index,verify_pre_guardian
def provision():
 from .history_phase import require_consumed
 from aeris_runtime.integrated_release import bound_candidate
 require_consumed('fresh-install',bound_candidate()[1])
 q=assess(role_name='fresh-install')
 if not all(q[k]for k in('diskWholeAdmitted','artifactWholeAdmitted','metadataSourceInventoryAdmitted')):
  raise ValueError('RC02_PROFILE_ADMISSION_REFUSED_NO_CREATION')
 from aeris_runtime.monitor import host_power
 power=host_power()
 if not power['AC']and power['batteryPercent']<30:raise ValueError('RC02_PROFILE_POWER_ENTRY_GUARD')
 spec=json.loads((ROOT/'planning/betasimrc02/g0qualify12/fresh-emulator-spec.json').read_bytes())
 home=ROOT/'.local/betaintegrated01/betasim-g0-qualify12';avd=home/'avd/aeris-beta-m1.avd'
 if spec['AVD']!=str(avd)or spec['ANDROID_USER_HOME']!=str(home):raise ValueError('RC02_PROFILE_SOURCE_SCOPE')
 rows={avd/'config.ini':expected_config(ROOT),avd.parent/'aeris-beta-m1.ini':expected_index(ROOT)}
 if hashlib.sha256(rows[avd/'config.ini']).hexdigest()!=spec['AVDConfigSHA256']:raise ValueError('RC02_PROFILE_CONFIG_PIN')
 if home.exists():
  return {'profile':str(avd),'verifiedPreboot':verify_pre_guardian(ROOT,spec),'AndroidStarted':False,'userdataCopied':False}
 for p,raw in rows.items():
  from aeris_runtime.metadata_campaign import disk_guard
  disk_guard(ROOT,32768+len(raw))
  if any(x.is_symlink()for x in[p,*p.parents]):raise ValueError('RC02_PROFILE_NO_ALIAS')
  p.parent.mkdir(parents=True,exist_ok=True)
  if p.exists():
   if not p.is_file()or p.stat().st_nlink!=1 or p.read_bytes()!=raw:raise ValueError('RC02_PROFILE_NO_OVERWRITE')
  else:
   with p.open('xb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
   fd=os.open(p.parent,os.O_RDONLY|os.O_DIRECTORY)
   try:os.fsync(fd)
   finally:os.close(fd)
 # Original full argv/seed/config/namespace verifier; no SDK process starts here.
 proof=verify_pre_guardian(ROOT,spec)
 return {'profile':str(avd),'verifiedPreboot':proof,'AndroidStarted':False,'userdataCopied':False}
