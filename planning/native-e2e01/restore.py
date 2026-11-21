"""Repeat only previously authorized exact-byte paths; never overwrite."""
import hashlib,json,os,stat,subprocess,shutil
from pathlib import Path
R=Path(__file__).resolve().parents[2];A=Path(__file__).resolve().parent
sha=lambda raw:hashlib.sha256(raw).hexdigest()
entry=json.loads((A/'entry-integrity.json').read_text());missing=entry['missing'];allowed={}
for name in ('planning/workspace-review07/verification/restoration-plan02.json','planning/betasimrc02/lifecycle23-admission-recheck-20261111/restoration-plan.json','planning/beta-sim-integrated02/restoration54.json'):
 d=json.loads((R/name).read_text());rows=d.get('rows',[])if isinstance(d,dict)else d
 for row in rows:allowed[row.get('path',row.get('target'))]=row
assert all(n in allowed and allowed[n]['sha256']==v['sha256']for n,v in missing.items())
assert shutil.disk_usage(R).free>=10*2**30+32*2**20
donors={}
for h in {r['sha256']for r in missing.values()}:
 candidates=[p for p in (R/'evidence').glob('*/candidates/*')if p.is_file()and p.stem==h]
 candidates += [p for p in (R/'evidence').glob('*/candidates/objects/*')if p.is_file()and p.name==h]
 candidates += [R/row['source']['path']for row in allowed.values()if row.get('sha256')==h and isinstance(row.get('source'),dict)and row['source'].get('kind')=='FILE'and(R/row['source']['path']).is_file()]
 candidates += [R/n for n in json.loads((A/'donors.json').read_text()).get(h,[])]
 p=next((p for p in candidates if not p.is_symlink()and not p.stat().st_mode&0o222 and sha(p.read_bytes())==h),None)
 assert p is not None,('NO_EXACT_DONOR',h);donors[h]=p
fonts=json.loads((A/'missing-product-inputs.json').read_text());fontRaw={}
for n,h in fonts.items():
 assert n in ('native/betasim-integrated01/assets/fonts/Barlow-Medium.ttf','native/betasim-integrated01/assets/fonts/Barlow-SemiBold.ttf')
 raw=subprocess.check_output(['git','show','HEAD:'+n],cwd=R);assert sha(raw)==h;fontRaw[n]=raw
plan=[{'path':n,'sha256':v['sha256'],'donor':str(donors[v['sha256']].relative_to(R)),'method':'PREVIOUSLY_AUTHORIZED_IMMUTABLE_ALIAS'}for n,v in missing.items()]+[{'path':n,'sha256':sha(raw),'donor':'Git HEAD','method':'PREVIOUSLY_AUTHORIZED_FONT_EXACT_BYTES'}for n,raw in fontRaw.items()]
assert not(A/'restore-result.json').exists();(A/'restore-plan.json').write_text(json.dumps(plan,indent=2)+'\n');done=[]
for row in plan:
 target=R/row['path'];assert not os.path.lexists(target)
 if row['method'].endswith('ALIAS'):os.link(R/row['donor'],target,follow_symlinks=False)
 else:
  fd=os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o644)
  with os.fdopen(fd,'wb')as f:f.write(fontRaw[row['path']]);f.flush();os.fsync(f.fileno())
 assert sha(target.read_bytes())==row['sha256'];done.append(row)
(A/'restore-result.json').write_text(json.dumps({'status':'EXACT_PREVIOUSLY_AUTHORIZED_RESTORATION_PASS','paths':len(done),'overwritten':0,'originalIncidentPreserved':True,'rows':done},indent=2)+'\n');print('Restored',len(done),'exact authorized paths, no overwrites')
