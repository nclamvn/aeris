"""Prepare a SHA-bound supervisor, without executing or granting writer rights."""
import hashlib,importlib.util,json
from pathlib import Path
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1]
PIN='714d0b505b3ab5791f2ed2755f731add44d1341a626dadfeb980794a68099b29'
spec=importlib.util.spec_from_file_location('retained_supervisor_builder',REPO/'planning/beta-sim-integrated02/supervisor_r2_build.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
raw=module.produce(PIN,'runtime').replace(b'planning/beta-sim-integrated02/runtime',b'planning/source-zip08/runtime').replace(b'beta-sim-integrated02-r2',b'source-zip08')
compile(raw,'<source-zip08 supervisor>','exec',dont_inherit=True)
path=REPO/'planning/betarc01/source-zip08-supervisor.py'
if path.exists():assert path.read_bytes()==raw
else:
 import os
 fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o444)
 with os.fdopen(fd,'wb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
lock=json.loads((AREA/'release-lock.json').read_bytes());lock['supervisor']={'path':str(path.relative_to(REPO)),'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
(AREA/'release-lock.json').write_text(json.dumps(lock,sort_keys=True,indent=2)+'\n')
print(json.dumps(lock['supervisor']))
