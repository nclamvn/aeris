"""Prepare new bootstraps with explicit re-enrollment, no sealed publication."""
import hashlib,json,zlib,base64,re,os
from pathlib import Path
A=Path(__file__).resolve().parent;R=A.parents[1];H=A/'runtime';OLD=R/'planning/nativecockpit15r1/runtime'
H.mkdir(exist_ok=True)
record=json.loads((A/'host-observation.json').read_text());raw=(json.dumps(record,sort_keys=True,separators=(',',':'))+'\n').encode();helper=(A/'boot_contract.py').read_text();helper='\n'.join(l for l in helper.splitlines()if not l.lstrip().startswith('#'))+'\n'
helper+='\nHOST_RECEIPT='+repr(base64.b85encode(zlib.compress(raw,9)).decode())+'\nHOST_RECEIPT_SHA='+repr(hashlib.sha256(raw).hexdigest())+'\n'
launcher=(OLD/'launcher.py').read_text().replace('from polygon_capsule import BASE, FIRST, load, load_base, need, use_selected','from polygon_capsule import BASE, FIRST, load, load_base, need, use_selected, sha, read_regular')
assert launcher.count('\ndef run(')==1;launcher=launcher.replace('\ndef run(', '\n'+helper+'\ndef run(',1)
loader=(OLD/'polygon_capsule.py').read_text();loader=loader.replace("SLOTS = ('m6501', 'm6502', 'm6503', 'r981', 'm6504', 'r982')","SLOTS = ('m6601', 'm6602', 'm6603', 'r983', 'm6604', 'r984')")
anchor='    if not linux_ap:\n        return candidate.load(path, BASE)';assert loader.count(anchor)==1;loader=loader.replace(anchor,'    if not linux_ap:\n        from launcher import current_base\n        return current_base(path)')
for name,text in [('launcher.py',launcher),('polygon_capsule.py',loader)]:
 raw=text.encode();assert len(raw)<=16384,(name,len(raw));compile(raw,str(H/name),'exec',dont_inherit=True)
 p=H/name;assert not p.exists();p.write_bytes(raw)
print('Prepared explicit host-bound bootstrap bytes',len(launcher.encode()),len(loader.encode()))
