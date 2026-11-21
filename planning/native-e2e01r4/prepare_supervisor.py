import importlib.util,json,hashlib,os,re
from pathlib import Path
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1]
from sealed_selection import selection
lock=json.loads((AREA/'release-lock.json').read_text());PIN=lock['candidateSHA256']
with selection():
 from aeris_runtime.control_publications import PREFIX
 assert re.fullmatch('[a-z0-9-]{1,64}',PREFIX)and PREFIX=='native-e2e01r4'
sp=importlib.util.spec_from_file_location('supervisor_builder',REPO/'planning/beta-sim-integrated02/supervisor_r2_build.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
raw=m.produce(PIN,'runtime').replace(b'planning/beta-sim-integrated02/runtime',b'planning/native-e2e01r4/runtime').replace(b'beta-sim-integrated02-r2',PREFIX.encode())
raw=raw.replace(b'allocated = zip_allocated + sum',b"need((A7/'emulator-spec.json').read_bytes()==(REPO/'planning/native-e2e01r3/runtime/emulator-spec.json').read_bytes()and (A7/'emulator-spec.json').stat().st_ino==(REPO/'planning/native-e2e01r3/runtime/emulator-spec.json').stat().st_ino and (A7/'emulator-spec.json').stat().st_dev==(REPO/'planning/native-e2e01r3/runtime/emulator-spec.json').stat().st_dev,'SHARED_UNUSED_PROFILE_SPEC_INODE')\n    allocated = zip_allocated + sum")
raw=raw.replace(b'from aeris_runtime.candidate import allocated_artifact_union',b'from launcher import current_artifact_union as allocated_artifact_union')
raw=raw.replace(b'allocated = zip_allocated + sum(p.stat().st_blocks * 512 for p in\n                                   (A7 / \'launcher.py\', A7 / \'polygon_capsule.py\'))',b'allocated = zip_allocated + launcher._engine_bootstrap_charge()')
path=REPO/'planning/betarc01'/(PREFIX+'-supervisor.py');compile(raw,str(path),'exec',dont_inherit=True);assert not path.exists()
fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o444)
with os.fdopen(fd,'wb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
lock['supervisor']={'path':str(path.relative_to(REPO)),'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),'receiptPrefixFromSealedSource':PREFIX};(AREA/'release-lock.json').write_text(json.dumps(lock,sort_keys=True,indent=2)+'\n');print(json.dumps(lock['supervisor']))
