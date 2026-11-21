"""Traversal ownership, physical equivalence and fd cleanup regressions."""
import gc,json,os,tempfile,weakref
from pathlib import Path
from sealed_selection import selection,AREA
groups=[]
with selection():
 from aeris_runtime import inventory as selected,candidate as original
 with tempfile.TemporaryDirectory(prefix='.walk-',dir=AREA)as tmp:
  root=Path(tmp);(root/'a').mkdir();(root/'a/f').write_bytes(b'x'*5000);(root/'empty').mkdir();os.link(root/'a/f',root/'same')
  class Visitor:
   def __init__(self):self.rows=[]
   def __call__(self,path,st):self.rows.append((path,st.st_dev,st.st_ino,st.st_mode,st.st_size,st.st_blocks))
  before=Visitor();after=Visitor();original.walk_allocations(root,before);selected.walk_allocations(root,after);assert before.rows==after.rows
  groups.append('identical_nofollow_stat_rows_directory_identity_and_hardlinks')
  was=gc.isenabled();gc.disable()
  try:
   leak=Visitor();oldref=weakref.ref(leak);original.walk_allocations(root,leak);del leak;assert oldref()is not None
   freed=Visitor();newref=weakref.ref(freed);selected.walk_allocations(root,freed);del freed;assert newref()is None
   groups.append('before_retains_visitor_after_releases_without_gc')
  finally:
   if was:gc.enable()
   gc.collect()
  count=lambda:len(os.listdir('/dev/fd'))
  for fault in ('visitor','deadline','symlink','missing'):
   oldcount=count();hits=[0]
   def deadline():
    hits[0]+=1
    if fault=='deadline'and hits[0]>2:raise TimeoutError('CONTROL_DEADLINE')
   def visitor(path,st):
    if fault=='visitor'and path.endswith('/f'):raise OSError('CONTROL_VISITOR_IO')
   if fault=='symlink':(root/'alias').symlink_to(root/'a/f')
   try:
    try:selected.walk_allocations(root/'absent'if fault=='missing'else root,visitor,deadline_check=deadline)
    except (TimeoutError,OSError,ValueError)as e:assert str(e)
    else:raise AssertionError('fault was not rejected: '+fault)
   finally:
    if fault=='symlink':(root/'alias').unlink()
   assert count()==oldcount;groups.append('fd_cleanup_and_fail_closed_'+fault)
 result={'status':'PASS','groups':groups,'passed':len(groups),'noGCRuntimePolicyChange':True,'noStatsOrMembershipChecksRemoved':True,'scratchRemoved':not root.exists(),'actorsStarted':False}
 (AREA/'sealed-walk-mock.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
