"""Bounded sealed-source producer regression, no Android/SDK actor."""
import json,os,subprocess,sys
from pathlib import Path
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1]
if (AREA/'sealed-mock.json').exists():raise ValueError('SEALED_MOCK_EVIDENCE_ALREADY_EXISTS_NO_OVERWRITE')
cases=('console-normal','console-failure','console-underfunded','audit-normal','audit-full-failure','stage','stage-normal-drain','foreign','foreign-after-eof')
rows=[]
for case in cases:
 p=subprocess.run([sys.executable,'-B',str(AREA/'test_sealed.py'),case],cwd=REPO,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'},capture_output=True,timeout=40)
 (AREA/(case+'.stdout')).write_bytes(p.stdout);(AREA/(case+'.stderr')).write_bytes(p.stderr)
 row={'case':case,'exit':p.returncode,'pass':p.returncode==0};rows.append(row)
 if p.returncode:break
result={'status':'PASS'if len(rows)==len(cases)and all(r['pass']for r in rows)else 'FAIL','candidateSHA256':json.loads((AREA/'release-lock.json').read_text())['candidateSHA256'],'cases':rows,'scope':'SEALED_ZIP_REAL_OS_PRODUCERS_MOCK_SOURCE_IDENTITY_AND_INVENTORY','actorAuthority':False}
(AREA/'sealed-mock.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(json.dumps(result))
raise SystemExit(0 if result['status']=='PASS'else 1)
