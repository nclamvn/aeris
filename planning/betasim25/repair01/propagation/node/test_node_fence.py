"""Real Node FD-component fixture, no companion/server/SDK/flight execution."""
import importlib.util
import json
import os
from pathlib import Path
import select
import subprocess
import tempfile
import unittest

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('node_fixture_python_fence',HERE.parents[1]/'fence_component.py')
F=importlib.util.module_from_spec(spec);spec.loader.exec_module(F)
NODE='/usr/local/bin/node'

class NodeFenceTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory(prefix='codex-tmp-node-fence-',dir=HERE)
  self.root=Path(self.temp.name)
  self.paths=[self.root/'ledger.lock',self.root/'escrow.lock']
  for p in self.paths:p.touch(mode=0o600)
  self.supervisor=F.SupervisorFence.acquire(*map(str,self.paths),expected=[F.observe_lock(str(p))for p in self.paths])
 def tearDown(self):
  try:self.supervisor.close()
  finally:self.temp.cleanup()
 def case(self,kind):
  options=self.supervisor.spawn_kwargs()
  if kind=='eof':self.supervisor.close_signal()
  if kind=='data':os.write(self.supervisor.write,b'x')
  p=subprocess.Popen([NODE,str(HERE/'node-fixture.mjs'),kind],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,**options)
  try:
   prefix=b''
   if kind=='queue-eof':
    self.assertTrue(select.select([p.stdout],[],[],5)[0],'FIXTURE_READY_TIMEOUT')
    prefix=p.stdout.readline();self.assertEqual(prefix,b'READY\n')
    self.supervisor.close_signal();p.stdin.write(b'CONTINUE\n');p.stdin.flush()
   out,err=p.communicate(timeout=5)
   self.assertEqual(p.returncode,0,(kind,prefix+out,err))
   self.assertEqual(err,b'')
   self.assertLessEqual(len(prefix+out),2048)
   value=json.loads(out);self.assertTrue(value['passed']);self.assertFalse(value['actualApplicationActors'])
   if kind not in('eof','data','queue-eof'):self.supervisor.check_ingress()
   return value
  finally:
   if p.poll()is None:p.kill();p.wait(timeout=2)
   for stream in(p.stdin,p.stdout,p.stderr):
    if not stream.closed:stream.close()
 def test_live_bigint_stat_exact_no_authority(self):self.case('live')
 def test_unsigned_high_bit_pipe_inode_exact(self):
  for _ in range(64):
   if self.supervisor.read_identity['ino']>=2**63:break
   self.supervisor.close()
   self.supervisor=F.SupervisorFence.acquire(*map(str,self.paths),expected=[F.observe_lock(str(p))for p in self.paths])
  self.assertGreaterEqual(self.supervisor.read_identity['ino'],2**63,'OWNED_DARWIN_HIGH_BIT_FIXTURE_UNAVAILABLE')
  self.case('live')
 def test_number_stat_refused(self):self.case('bad-stat-number')
 def test_unsafe_fd_refused(self):self.case('unsafe-fd')
 def test_wrong_path_refused(self):self.case('wrong-path')
 def test_wrong_mode_refused(self):self.case('wrong-mode')
 def test_duplicate_json_refused(self):self.case('duplicate-json')
 def test_nonpipe_type_refused(self):self.case('pipe-type')
 def test_eof_sticky_no_new_requests(self):self.case('eof')
 def test_unexpected_byte_sticky_not_heartbeat(self):self.case('data')
 def test_closed_fd_refused(self):self.case('closed-fd')
 def test_reused_fd_refused(self):self.case('reused-fd')
 def test_eof_between_enqueue_and_dispatch(self):self.case('queue-eof')
 def test_companion_template_only_finite_changes(self):
  source=(HERE/'companion.mjs').read_text()
  self.assertIn("import{inheritedNodeFenceFromEnvironment,guardWriterRequests}from'./node-fence.mjs';",source)
  self.assertIn('const verifyGuard=()=>{inheritedFence.checkIngress();',source)
  self.assertIn('verifyGuard();writer=guardWriterRequests(await new ProductWriterClient(descriptor.writer).open(),inheritedFence);',source)
  self.assertNotIn('inheritedFence.close()',source)
  restored=source.replace("import{inheritedNodeFenceFromEnvironment,guardWriterRequests}from'./node-fence.mjs';\n",'',1)
  restored=restored.replace('const inheritedFence=inheritedNodeFenceFromEnvironment();inheritedFence.checkIngress();\n','',1)
  restored=restored.replace('const verifyGuard=()=>{inheritedFence.checkIngress();','const verifyGuard=()=>{',1)
  restored=restored.replace(' verifyGuard();writer=guardWriterRequests(await new ProductWriterClient(descriptor.writer).open(),inheritedFence);\n // Retain inherited lock/read FDs until actual process exit. Parent owns\n // the epoch and already-admitted request drain, including failed shutdown.',
   ' writer=await new ProductWriterClient(descriptor.writer).open();',1)
  original=HERE.parents[3]/'betasimrc02/runtime/companion.mjs'
  self.assertEqual(restored,original.read_text())
  result=subprocess.run([NODE,'--check',str(HERE/'companion.mjs')],capture_output=True,timeout=5)
  self.assertEqual(result.returncode,0,result.stderr)

if __name__=='__main__':unittest.main(verbosity=2)
