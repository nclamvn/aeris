"""Admit only two tiny profile files, then verify the actual preboot footprint."""
from pathlib import Path
import datetime,hashlib,json,os,shutil,sys,time
R=Path(__file__).resolve().parents[2];E=R/'evidence/betaandroid01'
def digest(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  for b in iter(lambda:f.read(2**20),b''):h.update(b)
 return h.hexdigest()
def main():
 choice=json.loads((E/'fresh-candidate01.json').read_bytes());c=R/choice['candidatePath'];os.environ.update(AERIS_REPOSITORY_ROOT=str(R),AERIS_CANDIDATE_DIR=str(c),AERIS_CANDIDATE_SHA256=choice['candidateSHA256']);sys.path[:0]=[str(c/'source'),str(R)]
 from aeris_runtime.candidate import load,allocated_artifact_union,CAP
 from aeris_runtime.pipeline_contract import require_closed_contract,artifact_cap_contract
 from aeris_runtime.monitor import host_power
 from aeris_runtime.policy import case_budget
 from planning.betaandroid01.fresh import avd_gate
 from planning.betaandroid01.fresh.admission import assess_resources
 from planning.betaandroid01.fresh.guarded_transport import verify_selected_receiver
 from types import SimpleNamespace
 m=load(c,choice['candidateSHA256']);require_closed_contract();artifact_cap_contract(m);verify_selected_receiver(SimpleNamespace(repo=R,manifest=m))
 specpath=R/choice['profile'];assert digest(specpath)==m['productSourceSHA256'][choice['profile']];spec=json.loads(specpath.read_bytes());home=Path(spec['ANDROID_USER_HOME']);avd=Path(spec['AVD'])
 assert home==R/'.local/betaintegrated01/fresh-registry17'and avd==home/'avd/aeris-beta-m1.avd'and not home.exists(),'FRESH_PROFILE_ONLY_NO_REUSE_OR_WIPE'
 assert not any(p.is_symlink()for p in[home,*home.parents])
 power=host_power();free=shutil.disk_usage(R).free;resources=assess_resources(case_budget(free,180),allocated_artifact_union(c.parent),power);assert not resources['blockers'],'PROFILE_RESOURCE_ADMISSION:'+str(resources['blockers'])
 for key,row in spec['prerequisites'].items():
  if key=='avdIndex':continue
  p=Path(row['path']);assert p.is_file()and not any(q.is_symlink()for q in[p,*p.parents]);assert digest(p)==row['sha256'],'CACHED_SDK_PIN:'+key
 # This admits profile creation, not an emulator. Its full6GiB first-boot
 # reserve is already included by assess_resources, no sparse-file credit.
 resources2=assess_resources(case_budget(shutil.disk_usage(R).free,180),allocated_artifact_union(c.parent),host_power());assert not resources2['blockers'],'LIVE_PROFILE_ADMISSION'
 intent={'format':'aeris-fresh-profile-creation-admission','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'candidateSHA256':choice['candidateSHA256'],'specSHA256':digest(specpath),'resourceScreen':resources2,'SDKPinsVerified':spec['prerequisites'],'scope':'PROFILE_CREATION_ONLY_NOT_RUNTIME_ADMISSION','runtimeStarted':False,'maximumProfileWrites':2,'existingProfileReused':False}
 with(E/'fresh-profile-admission01.json').open('x')as f:json.dump(intent,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 avd.mkdir(parents=True,exist_ok=False)
 for p,raw in[(avd/'config.ini',avd_gate.expected_config(R)),(avd.parent/'aeris-beta-m1.ini',avd_gate.expected_index(R))]:
  with p.open('xb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
 for p in[avd,avd.parent,home]:
  fd=os.open(p,os.O_RDONLY);os.fsync(fd);os.close(fd)
 proof=avd_gate.verify_pre_guardian(R,spec)
 with(E/'fresh-profile-provision01.json').open('x')as f:json.dump(proof,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps({'status':'FRESH_PROFILE_VERIFIED_NO_EMULATOR','AVD':str(avd),'candidateSHA256':choice['candidateSHA256'],'preboot':proof}))
if __name__=='__main__':main()
