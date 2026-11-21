"""Source-only supervisor stack diagnosis. No --execute and no writer grant."""
import collections,faulthandler,json,runpy,signal,sys,time,traceback
from pathlib import Path
A=Path(__file__).resolve().parent;R=A.parents[1];lock=json.loads((A/'release-lock.json').read_text())
assert not(R/'evidence/betarc01/m6601').exists()
path=R/lock['supervisor']['path']
sys.argv=[str(path),'--role','fresh-install','--sha256',lock['candidateSHA256'],'--supervisor-sha',lock['supervisor']['sha256']]
calls=collections.Counter();started=time.monotonic()
def track(frame,event,arg):
 if event=='call':
  name=frame.f_code.co_filename
  if 'aeris'in name or frame.f_code.co_name in ('current_product_validate','current_base','host_receipt'):calls[(name,frame.f_code.co_name)]+=1
def deadline(*args):raise TimeoutError('DIAGNOSTIC_SOURCE_ONLY_85S_NO_ACTORS')
signal.signal(signal.SIGALRM,deadline);signal.alarm(85)
with(A/'admission-python-stack2.txt').open('x')as out:
 faulthandler.dump_traceback_later(20,repeat=True,file=out)
 sys.setprofile(track)
 try:runpy.run_path(str(path),run_name='__main__')
 except BaseException:traceback.print_exc()
 finally:
  sys.setprofile(None);signal.alarm(0);faulthandler.cancel_dump_traceback_later()
  (A/'admission-call-counts2.json').write_text(json.dumps({'diagnosticOnly':True,'durationSeconds':time.monotonic()-started,'calls':[{'source':n,'function':f,'count':c}for(n,f),c in calls.most_common(50)],'slotCreated':(R/'evidence/betarc01/m6601').exists()},indent=2)+'\n')
