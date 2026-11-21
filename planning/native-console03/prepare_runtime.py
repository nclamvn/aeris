"""Prepare the original six-role supervisor after sealing; no launch or authority publication."""
from pathlib import Path
import hashlib,json,os
A=Path(__file__).resolve().parent;R=A.parents[1]
sha=lambda raw:hashlib.sha256(raw).hexdigest()
lock=json.loads((A/'release-lock.json').read_text());PIN=lock['candidateSHA256'];bundle=R/lock['candidatePath'];assert sha(bundle.read_bytes())==PIN
old=R/'planning/betarc01/native-e2e01r4-specfix-supervisor.py';source=old.read_text()
assert sha(old.read_bytes())=='96bb1f006b0dba84aafc7111f798846441507655bde7b12c50056827cfbb290b'
source=source.replace('native-e2e01r4','native-console03').replace('e23325f97829dc4905fce3f7f60d4a6b20fcb32083ea1b9e0367f3e3afa85e69',PIN)
old_guard="need((A7/'emulator-spec.json').read_bytes()==(REPO/'planning/native-e2e01r3/runtime/emulator-spec.json').read_bytes()and (A7/'emulator-spec.json').stat().st_nlink==1,'SINGLE_LINK_UNUSED_PROFILE_SPEC')"
new_guard="need(sha((A7/'emulator-spec.json').read_bytes())==seal['resolved']['emulator-spec.json']and (A7/'emulator-spec.json').stat().st_nlink==1,'SINGLE_LINK_SELECTED_PROFILE_SPEC')"
assert source.count(old_guard)==1;source=source.replace(old_guard,new_guard)
path=R/'planning/betarc01/native-console03-specfix-supervisor.py'
assert source.count("and Path(__file__) == REPO / '"+str(path.relative_to(R))+"'")==1, 'PUBLISHED_PATH_MUST_MATCH_ACTUAL_MAIN_GUARD'
compile(source,str(path),'exec',dont_inherit=True);assert not path.exists()
fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o444)
with os.fdopen(fd,'wb')as f:f.write(source.encode());f.flush();os.fsync(f.fileno())
lock['supervisor']={'path':str(path.relative_to(R)),'sha256':sha(source.encode()),'bytes':len(source.encode()),'sameSixRoleGuardedCoordinator':True};(A/'release-lock.json').write_text(json.dumps(lock,sort_keys=True,indent=2)+'\n')
print(json.dumps({'status':'PREPARED_NO_ACTORS_NO_PUBLICATIONS','supervisor':lock['supervisor']}))
