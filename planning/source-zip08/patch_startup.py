"""Source patch only; preserve immutable ZIPs, file hashing and guard predicates."""
from pathlib import Path
import sys,json,hashlib
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1]
sys.path.insert(0,str(REPO/'planning/lock-contract07'))
from sealed_selection import selection
with selection()as(_,s):
 raw=s['aeris_runtime/emulator.py'].decode();assert raw.count('sha(__file__)')==4
 helper='''def guardian_source_sha():
 """Hash the exact selected module after its origin and live predicate checks."""
 import sys
 from .writer_contract_adapter import original
 return hashlib.sha256(original(sys.modules[__name__],'emulator')).hexdigest()

'''
 raw=raw.replace('STOP=False\n',helper+'STOP=False\n',1).replace('sha(__file__)','guardian_source_sha()')
 (AREA/'source/emulator.py').write_text(raw)
 raw=s['aeris_runtime/host_health.py'].decode()
 before="{'path':audit['path'],'bytes':audit['bytes'],'sha256':audit['sha256'],'throughSeq':audit['committedSeq'],'durable':True}"
 after="{**{k:audit[k]for k in('storageLayout','logicalPath','logicalReference')if k in audit},'path':audit['path'],'bytes':audit['bytes'],'sha256':audit['sha256'],'throughSeq':audit['committedSeq'],'durable':True}"
 assert raw.count(before)==2;raw=raw.replace(before,after)
 (AREA/'source/host_health.py').write_text(raw)
 for p in(AREA/'source').glob('*.py'):compile(p.read_bytes(),str(p),'exec',dont_inherit=True)
 print(json.dumps({'status':'SOURCE_ONLY_PATCHED','selfHashCallsFixed':4,'auditReferenceCallSitesFixed':2,'binaryConfigHashCallsUnchanged':True}))
