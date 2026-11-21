"""Reproducible filesystem-only refusal fixtures; never mutate historical trees."""
import json,os,tempfile
from pathlib import Path
from selected import selection,AREA
if (AREA/'fault-fixtures.json').exists():raise ValueError('KEEP_EXISTING_FAULT_EVIDENCE_USE_NEW_NAMESPACE')
rows=[]
with selection():
 from aeris_runtime.candidate import walk_allocations
 for case in('symlink','visitor-io-error','directory-replacement','deadline'):
  with tempfile.TemporaryDirectory(prefix='.inv09-',dir=AREA)as tmp:
   root=Path(tmp);(root/'sub').mkdir();(root/'sub/data').write_bytes(b'fixture');seen=[];checks=[0];before=len(os.listdir('/dev/fd'))
   if case=='symlink':(root/'link').symlink_to(root/'sub/data')
   def visit(name,value):
    seen.append(name)
    if case=='visitor-io-error'and name.endswith('/data'):raise FileNotFoundError('MOCK_DISAPPEARING_ENTRY_NO_SUPPRESSION')
    if case=='directory-replacement'and name==str(root/'sub'):os.rename(root/'sub',root/'old');(root/'sub').mkdir()
   def check():
    checks[0]+=1
    if case=='deadline'and checks[0]>=3:raise TimeoutError('MOCK_ORIGINAL_DEADLINE')
   try:walk_allocations(root,visit,deadline_check=check)
   except Exception as e:rows.append({'case':case,'pass':True,'error':type(e).__name__+':'+str(e),'visitedPrefixEntries':len(seen)})
   else:raise AssertionError('MISSING_REFUSAL:'+case)
   assert len(os.listdir('/dev/fd'))==before
(AREA/'fault-fixtures.json').write_text(json.dumps({'status':'PASS','cases':rows,'fixtureOnly':True,'historicalFilesChanged':False,'fdLeaks':0},sort_keys=True,indent=2)+'\n')
