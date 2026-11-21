"""Prepare a SHA-bound supervisor, without executing or granting writer rights."""
import hashlib,importlib.util,json
from pathlib import Path
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1]
PIN='6658d8f4a7760f2374e6cad9a1a6e4a91237b0270ad9b20491d9d63a27a0675b'
spec=importlib.util.spec_from_file_location('retained_supervisor_builder',REPO/'planning/beta-sim-integrated02/supervisor_r2_build.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
raw=module.produce(PIN,'runtime').replace(b'planning/beta-sim-integrated02/runtime',b'planning/lock-contract07/runtime').replace(b'beta-sim-integrated02-r2',b'lock-contract07')
compile(raw,'<lock-contract07 supervisor>','exec',dont_inherit=True)
path=REPO/'planning/betarc01/lock-contract07-supervisor.py'
if path.exists():assert path.read_bytes()==raw
else:
 import os
 fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o444)
 with os.fdopen(fd,'wb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
lock=json.loads((AREA/'release-lock.json').read_bytes());lock['supervisor']={'path':str(path.relative_to(REPO)),'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
(AREA/'release-lock.json').write_text(json.dumps(lock,sort_keys=True,indent=2)+'\n')
print(json.dumps(lock['supervisor']))
