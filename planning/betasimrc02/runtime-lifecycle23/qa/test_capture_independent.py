"""Actual entry capture/terminal with genuine source H and real OS pipes.
Only process transport, H13 schema DATA and temporary paths are fixtures.
No admission/source callback returns fabricated PASS; no native/C0 acceptance.
"""
from pathlib import Path
from unittest.mock import patch
import hashlib,importlib,json,os,sys,unittest
AREA=Path(__file__).resolve().parents[1];ROOT=AREA.parents[2]
sys.dont_write_bytecode=True;sys.path.insert(0,str(ROOT))
C=importlib.import_module('planning.betasimrc02.runtime-lifecycle23.qa.capture_fixture')
E,A,L,D,F,T=C.E,C.A,C.L,C.D,C.F,C.T
def sha(raw):return hashlib.sha256(raw).hexdigest()

class IndependentCaptureQA(unittest.TestCase):
 def test_actual_read_requests_never_observe_global_quota_plus_one(self):
  with C.world()as w:
   first=b'{"status":"UNSEEN_SOURCE_ONLY_DATA","payload":"'+os.urandom(500).hex().encode()+b'"}\n'
   normal=C.capture(w,F.ROLES[0],out=first);self.assertTrue(normal['originalCaptureComplete'])
   role=F.ROLES[1];argv,start=C.publish_intent(w,role);remaining=131072-len(first);payload=os.urandom(remaining+1);children=[];reads=[];read=os.read
   def spawn(*args,**kw):
    child=C.PipeChild(*args,out=b'',err=payload,code=0,**kw);children.append(child);return child
   def observed(fd,n):
    own=bool(children)and fd in(children[0].stdout.fileno(),children[0].stderr.fileno())
    if own:
     s=A.open_journal().cursor;available=min(131072-s['stdout']-s['stderr'],131072-(s['stdout']-s['start_stdout'])-(s['stderr']-s['start_stderr']))
     self.assertGreater(n,0);self.assertLessEqual(n,min(8192,available));reads.append((n,available))
    return read(fd,n)
   try:
    with patch.object(os,'read',observed):value=E.supervisor_capture_root(argv,role=role,candidate='a'*64,maximum=600,raw_start=start,spawn=spawn)
   finally:
    for child in children:child.join()
   self.assertTrue(reads);self.assertEqual(value['rootExit'],0);self.assertTrue(value['status'].startswith('FAILED'));self.assertFalse(value['originalCaptureComplete'])
   observed_total=sum(r['observedBytes']for r in value['observedRaw'].values());self.assertEqual(observed_total,remaining)
   self.assertEqual(sum(A.offsets().values()),131072);self.assertNotEqual(observed_total,len(payload))
   ref=value['raw']['stderr'];self.assertEqual(ref['bytes'],remaining);self.assertEqual(ref['sha256'],sha(payload[:remaining]))
   arena=A.ARENA.read_bytes();self.assertEqual(arena[:len(first)],first);self.assertEqual(arena[-remaining:][::-1],payload[:remaining])
   with self.assertRaises(ValueError):A.progress(A.open_journal())
   A.final_failure_once(ValueError('QUOTA_STOP_WITH_REAL_EXIT_ZERO_NOT_ACCEPTANCE'),role=role)
   terminal=json.loads(T.decode(L.TERMINAL.read_bytes(),D.typed_strings()));observation=terminal['captureObservation']
   self.assertEqual(observation['streams']['stderr']['observedBytes'],remaining);self.assertFalse(all(observation['pipeEOF'].values()))
   self.assertTrue(observation['resultCommitted']);self.assertFalse(terminal['arenaOriginal']['observedCountsKnown'])
   self.assertLessEqual(L.physical(L.EVIDENCE),136*1024);self.assertLessEqual(L.TERMINAL.stat().st_blocks*512,4096)
   self.assertEqual(L.physical(L.ENVELOPE_ROOT),L.LIMIT)
 def test_actual_cursor_or_result_poison_keeps_observation_and_original_cause(self):
  for point in('CURSOR_COMMIT','RESULT_AFTER_EOF'):
   with self.subTest(point=point),C.world()as w:
    role=F.ROLES[0];argv,start=C.publish_intent(w,role);payload=b'\0'*64 if point=='CURSOR_COMMIT'else b'{"status":"OS_DATA_AFTER_EOF"}\n';children=[];write=os.pwrite;primary=OSError('INJECTED_REAL_'+point);injected=[]
    def spawn(*args,**kw):
     child=C.PipeChild(*args,out=payload,err=b'',code=0,**kw);children.append(child);return child
    def partial(fd,raw,offset):
     if not injected and A.PACK.exists()and os.fstat(fd).st_ino==A.PACK.stat().st_ino:
      body=bytes(raw);hit=False
      if point=='CURSOR_COMMIT'and len(body)==256 and body[:4]==b'CS23':
       state=D._cell_read(body,sha(F.canonical(A.context())));hit=state['pending']is None and state['stdout']>0
      elif point=='RESULT_AFTER_EOF'and len(body)>=64 and body[:4]==b'CP23':hit=D.HEADER.unpack(body[:64])[2]==3
      if hit:
       # Real partial fixed-offset storage, followed by uncertain IO failure.
       write(fd,body[:64],offset);injected.append(True);raise primary
     return write(fd,raw,offset)
    try:
     with patch.object(os,'pwrite',partial):
      with self.assertRaises((ValueError,OSError))as caught:E.supervisor_capture_root(argv,role=role,candidate='a'*64,maximum=600,raw_start=start,spawn=spawn)
    finally:
     for child in children:child.join()
    self.assertTrue(injected);self.assertIn(str(A.PACK),L._POISONED)
    with self.assertRaises(ValueError):A.open_journal()
    # The independent sibling must survive the actual poisoned control file.
    read_bytes=Path.read_bytes
    def no_poisoned_reread(path):
     if path in(A.PACK,A.ARENA):raise AssertionError('KNOWN_POISONED_ORIGINAL_MUST_NOT_BE_REREAD')
     return read_bytes(path)
    with patch.object(Path,'read_bytes',no_poisoned_reread):A.final_failure_once(caught.exception,role=role)
    wire=L.TERMINAL.read_bytes();logical=T.decode(wire,D.typed_strings());terminal=json.loads(logical)
    self.assertLessEqual(len(logical),8192);self.assertLessEqual(len(wire),4096);self.assertLessEqual(L.TERMINAL.stat().st_blocks*512,4096)
    observation=terminal['captureObservation'];s=observation['streams']['stdout']
    self.assertEqual(s['observedBytes'],len(payload));self.assertEqual(s['capturedPrefixBytes'],len(payload));self.assertEqual(s['durableBytes'],len(payload))
    for key in('observedSHA256','capturedPrefixSHA256','durableSHA256'):self.assertEqual(s[key],sha(payload))
    self.assertTrue(s['durableComplete']);self.assertFalse(observation['resultCommitted'])
    if point=='CURSOR_COMMIT':self.assertFalse(observation['pipeEOF']['stdout'])
    else:self.assertTrue(all(observation['pipeEOF'].values()))
    self.assertFalse(terminal['arenaOriginal']['observedCountsKnown']);self.assertFalse(terminal['arenaOriginal']['committedCountsKnown'])
    if point=='CURSOR_COMMIT':self.assertIsInstance(terminal['arenaOriginal']['secondary'],dict)
    self.assertEqual(terminal['failure']['observedSHA256'],sha(primary.args[0].encode()))
    self.assertTrue(terminal['failure']['prefixComplete']);self.assertFalse(terminal['flightAcceptance']);self.assertFalse(terminal['authorityRestored'])
    self.assertEqual(A.ARENA.read_bytes()[:len(payload)],payload)
    before=L.TERMINAL.read_bytes()
    with self.assertRaises(ValueError):A.final_failure_once(ValueError('NO_SECOND_RESULT'),role=role)
    self.assertEqual(L.TERMINAL.read_bytes(),before);self.assertLessEqual(L.physical(L.ENVELOPE_ROOT),L.LIMIT)

if __name__=='__main__':unittest.main()
