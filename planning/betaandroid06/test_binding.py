"""Mock orchestration joins; device-capture primitives and TAR receiver have separate tests."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import sys,os,unittest,tempfile,json,shlex
R=Path(__file__).resolve().parents[2];os.environ['AERIS_REPOSITORY_ROOT']=str(R);sys.path[:0]=[str(R/'planning/betaandroid01/runtime/source'),str(R)]
from aeris_runtime import recovery06 as V
from planning.betaandroid06 import replay as P
class Binding(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(prefix='codex-tmp-binding06-',dir=Path(__file__).parent);self.addCleanup(self.tmp.cleanup);root=Path(self.tmp.name)/'m2505';(root/'reports').mkdir(parents=True);self.nonce='a'*32;self.candidate='b'*64;self.helper='c'*64;self.wrapper='d'*64;self.guest='/data/local/tmp/aeris-recovery06-'+self.nonce;self.plan=P.make_plan(self.candidate,self.helper,self.nonce);p=root/'reports/recovery06-plan.record';p.write_bytes(self.plan)
  self.owner=SimpleNamespace(root=root,digest=self.candidate,manifest={'productInputClosure':{'pins':{'planning/betaandroid06/recovery06.jar':self.helper,'planning/betaandroid06/run-guest.sh':self.wrapper}}},case={'device':SimpleNamespace(root=root/'android-api')})
  self.boot='5d040934-bcc1-4797-a6be-f639a33d9d03';self.v={'cold':{'kernelBootUUID':self.boot,'captures':[{'path':'/mock/before.tar','sha256':'1'*64},{'path':'/mock/after.tar','sha256':'2'*64}]},'planRef':{'path':str(p),'bytes':len(self.plan),'sha256':P.sha(self.plan)},'nonce':self.nonce,'guest':self.guest,'guardDev':'123','guardIno':'456','helperCommandRef':'helper-command','remoteHashRefs':{'helper':'helper-hash','plan':'plan-hash','wrapper':'wrapper-hash'}}
  self.report={'proofSHA256':'e'*64,'registryProof':{'registryHead':'f'*64,'originalInputFiles':{P.INDEX:{'sha256':'9'*64}}},'recoveryProof':{'doubleReadFinishedNs':'100','acquiredNs':'1','currentBoot':self.boot,'guardDev':'123','guardIno':'456'}}
  self.result={'proofSHA':'e'*64,'registrySHA':'9'*64,'registryHead':'f'*64,'commitStartedNs':'110','commitFinishedNs':'120','status':'UNUSED_RECOVERY_COMMITTED_NOT_FLIGHT'}
  self.expected=['shell','sh',self.guest+'/run.sh',self.boot,'123','456',P.anchor()['baseAPK']]
 def original(self,owner,ref,args):
  if ref=='helper-command':
   self.assertEqual(args,self.expected);return {'startedHostNs':20,'endedHostNs':30},P.encode('AERIS_RECOVERY06_COMMITTED_V1',self.result)
  h,path={'helper-hash':(self.helper,self.guest+'/recovery06.jar'),'plan-hash':(P.sha(self.plan),self.guest+'/plan.record'),'wrapper-hash':(self.wrapper,self.guest+'/run.sh')}[ref]
  self.assertEqual(args,['shell','sha256sum',path]);return {'endedHostNs':15},(h+'  '+path+'\n').encode()
 def verify(self):
  with patch.object(V,'verify_context',return_value=[{'finishedHostNs':10},{'startedHostNs':40}]),patch.object(V,'original',side_effect=self.original),patch.object(V,'receive',return_value=self.report):return V.verify_capture(self.owner,{'g110Recovery06':self.v})
 def test_valid_mock_binding(self):self.assertEqual(self.verify(),self.report)
 def test_plan_byte_rewrite_rejected(self):
  Path(self.v['planRef']['path']).write_bytes(self.plan+b'x')
  with self.assertRaises(ValueError):self.verify()
 def test_wrong_receiver_guest_scope_rejected(self):
  self.v['guest']+='/other'
  with self.assertRaises(ValueError):self.verify()
 def test_commit_200ms_not_relaxed(self):
  self.result['commitFinishedNs']='200000111'
  with self.assertRaises(ValueError):self.verify()
 def test_fence_kernel_mismatch_rejected(self):
  self.report['recoveryProof']['currentBoot']='cea8647d-e327-4e84-9f9d-8d83e2daa8f1'
  with self.assertRaises(ValueError):self.verify()
 def test_fence_inode_mismatch_rejected(self):
  self.report['recoveryProof']['guardIno']='457'
  with self.assertRaises(ValueError):self.verify()
 def test_guarded_wrapper_fits_unchanged_512byte_argv(self):
  a=['/opt/homebrew/share/android-commandlinetools/platform-tools/adb','-s','emulator-5582','shell',shlex.join(self.expected[1:])];self.assertLessEqual(len(P.canonical(a)),512)
if __name__=='__main__':unittest.main()
