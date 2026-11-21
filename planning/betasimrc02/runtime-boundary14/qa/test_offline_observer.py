"""Real bounded observer and durable publisher, OS-pipe/filesystem fixtures only.
No original historical checker or Android/SDK process is launched.
"""
from pathlib import Path
from contextlib import ExitStack
from unittest.mock import patch
import importlib,json,os,sys,tempfile,threading,unittest
HERE=Path(__file__).resolve().parent;BASE=HERE.parent;ROOT=BASE.parents[2]
sys.path[:0]=[str(ROOT),str(BASE/'runtime/source')]
O=importlib.import_module('planning.betasimrc02.runtime-boundary14.offline_audit')
L=importlib.import_module('planning.betasimrc02.runtime-boundary14.lifecycle')
class Pipes:
 def __init__(self,out,err):
  self.killed=False;self.threads=[]
  for label,raw in(('stdout',out),('stderr',err)):
   read,write=os.pipe();setattr(self,label,os.fdopen(read,'rb',buffering=0))
   def worker(fd=write,body=raw):
    try:
     for at in range(0,len(body),4096):os.write(fd,body[at:at+4096])
    except BrokenPipeError:pass
    finally:os.close(fd)
   thread=threading.Thread(target=worker);thread.start();self.threads.append(thread)
 def poll(self):return(-9 if self.killed else 0)if not any(t.is_alive()for t in self.threads)else None
 def kill(self):self.killed=True
 def wait(self,timeout=None):
  for t in self.threads:t.join(timeout)
  return -9 if self.killed else 0
class OfflineObserverQA(unittest.TestCase):
 def test_actual_selectors_complete_originals_and128k_eof_unknown(self):
  for out,err,complete in((b'actual-pipe-output',b'actual-pipe-error',True),(b'x'*131073,b'',False)):
   with self.subTest(complete=complete):
    value=O.capture_profile(['FIXTURE_NO_PROCESS'],spawn=lambda *a,**k:Pipes(out,err))
    self.assertEqual(value['complete'],complete);self.assertEqual(value['stdout'],out[:len(value['stdout'])]);self.assertEqual(value['stderr'],err[:len(value['stderr'])]);self.assertEqual(value['rootObservedBytes'],len(value['stdout'])+len(value['stderr']));self.assertLessEqual(value['rootObservedBytes'],131072)
    self.assertEqual(value['nestedCaptureCompleteness'],'NOT_INFERRED')
    if not complete:self.assertEqual(value['failure'],'INCOMPLETE_CAPTURE_PROFILE_EOF_UNKNOWN');self.assertEqual(value['rootObservedBytes'],131072)
 def test_exact_observed_failure_durable_within_same140k(self):
  with tempfile.TemporaryDirectory(prefix='offline-os-',dir=HERE)as name,ExitStack()as stack:
   root=Path(name);envelope=root/'evidence';home=envelope/'run';home.mkdir(parents=True)
   for key,value in(('ROOT',root),('ENVELOPE_ROOT',envelope),('EVIDENCE',home),('_POISONED',set())):stack.enter_context(patch.object(L,key,value))
   stack.enter_context(patch.object(O,'lifecycle',return_value=L))
   capture={'stdout':b'a'*65537,'stderr':b'b'*65535,'exit':-9,'complete':False,'rootObservedBytes':131072}
   ref=O.publish_failure(capture,'INCOMPLETE_CAPTURE_PROFILE_EOF_UNKNOWN');report=json.loads((root/ref['path']).read_bytes())
   for key in('stdout','stderr'):
    stream=report['rootObservedOriginals'][key];self.assertEqual((root/stream['path']).read_bytes(),capture[key]);self.assertEqual(stream['sha256'],O.sha(capture[key]))
   self.assertLessEqual(L.physical(envelope),140*1024);self.assertFalse(report['actorsAuthorized']);self.assertEqual(report['nestedCaptureCompleteness'],'NOT_INFERRED')
   with self.assertRaises(ValueError):O.publish_failure(capture,'FORBIDDEN_RETRY')
 def test_precapture_refusal_retains_source_predicate_without_str(self):
  class Hostile(ValueError):
   def __str__(self):raise AssertionError('DO_NOT_CALL_STR')
  with tempfile.TemporaryDirectory(prefix='offline-failure-os-',dir=HERE)as name,ExitStack()as stack:
   root=Path(name);envelope=root/'evidence';envelope.mkdir();home=envelope/'run'
   for key,value in(('ROOT',root),('ENVELOPE_ROOT',envelope),('EVIDENCE',home),('_POISONED',set())):stack.enter_context(patch.object(L,key,value))
   stack.enter_context(patch.object(O,'lifecycle',return_value=L))
   stack.enter_context(patch.object(O.runpy,'run_path',side_effect=Hostile('SOURCE_PREDICATE:/original/path')))
   stack.enter_context(patch.dict(sys.modules))
   for key in list(sys.modules):
    if key=='aeris_runtime'or key.startswith('aeris_runtime.'):sys.modules.pop(key)
   value=O.run_offline(publish=True);self.assertEqual(value['phase'],'ORIGINAL_GATE_SOURCE');self.assertFalse(value['actorsAuthorized']);self.assertEqual(value['capture']['rootObservedBytes'],0)
   report=json.loads((root/value['failureRef']['path']).read_bytes());self.assertEqual(report['phase'],'ORIGINAL_GATE_SOURCE');self.assertEqual(report['reason']['observedSHA256'],O.sha(b'SOURCE_PREDICATE:/original/path'));self.assertTrue(report['reason']['prefixComplete']);self.assertLessEqual(L.physical(envelope),4096)
if __name__=='__main__':unittest.main()
