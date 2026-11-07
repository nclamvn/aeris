from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch,Mock
import hashlib,json,os,sys,copy,unittest,contextlib
R=Path(__file__).resolve().parents[2];sys.path[:0]=[str(R/'planning/betaandroid01/runtime/source'),str(R)];os.environ['AERIS_REPOSITORY_ROOT']=str(R)
from aeris_runtime import domain_contract as D,product_native09 as N
from aeris_runtime.candidate import canonical
P='vn.rtr.aeris.betasim09'
class Domain(unittest.TestCase):
 def setUp(self):
  self.m={'native':{'sourceSHA256':'b'*64,'APK_SHA256':'a'*64}};self.digest=hashlib.sha256(canonical(self.m)).hexdigest();self.location='/data/app/~~mock/'+P+'-mock/base.apk';self.data={};self.commands={}
  def ref(n):return{'id':n}
  self.ref=ref
  def cmd(n,remote,out,t):
   self.commands[n]=({'startedHostNs':t,'endedHostNs':t+1,'stdoutRef':ref(n+'out'),'stderrRef':ref('empty'),'exit':0,'captureComplete':True},[],remote,out)
  cmd('presence',['pm','list','packages','--user','0',P],('package:'+P+'\n').encode(),2)
  cmd('cold',['sh','-c','if pidof '+P+' >/dev/null; then echo RUNNING; else echo ABSENT; fi'],b'ABSENT\n',1)
  cmd('path',['pm','path',P],('package:'+self.location+'\n').encode(),4)
  cmd('apk',['sha256sum',self.location],('a'*64+'  '+self.location+'\n').encode(),6)
  cmd('private',['run-as',P,'pwd','-P'],('/data/user/0/'+P+'\n').encode(),8)
  row=self.commands['presence'][0];self.data['presence']={'format':'aeris-fixed-development-application-presence','version':1,'package':P,'user':0,'classification':'PRESENT','originalCommandRef':ref('presence'),'stdoutRef':row['stdoutRef'],'stderrRef':row['stderrRef'],'exit':0,'captureComplete':True,'failure':None,'authorityGranted':False}
  self.data['domain']={'format':'aeris-root-observed-development-application-domain','version':1,'bindingKind':'FRESH_PRESENT_ORIGINALS','applicationId':P,'privateFilesDirectory':'/data/user/0/'+P+'/files','serial':'emulator-5582','sourceSHA256':'b'*64,'APKSHA256':'a'*64,'candidateSHA256':self.digest,'presenceObservationRef':ref('presence'),'presenceClassification':'PRESENT','installRef':None,'pathVerificationBasis':'PREINSTALL_PRESENT_PATH_VERIFICATION','coldBeforeRef':ref('cold'),'installedPathRef':ref('path'),'installedSHARef':ref('apk'),'actualPrivateDirectoryCommandRef':ref('private'),'nativeReportedApplicationId':False,'noInstallClearReset':True,'noAuthorityRestore':True}
 @contextlib.contextmanager
 def originals(self):
  def read(root,ref):return json.dumps(self.data[ref['id']]).encode()
  def command(root,ref):return self.commands[ref['id']]
  with patch('aeris_runtime.once_reader.read_ref',read),patch.object(D,'read_ref',read),patch.object(N,'read_ref',read),patch('aeris_runtime.status15_reader.command',command),patch.object(D,'command',command):yield
 def verify(self):
  with self.originals():return D.verify(Path('/mock'),self.ref('domain'),self.m)
 def test_valid_fresh_domain_generic_original_verifier(self):self.assertEqual(self.verify()['candidateSHA256'],self.digest)
 def test_missing_domain_no_device_dispatch(self):
  p=N.ProductNativeProbe09.__new__(N.ProductNativeProbe09);p.device=NS(root=Path('/mock'),command=Mock());p.application_domain_ref=None;p.manifest=self.m
  with self.assertRaisesRegex(ValueError,'REFERENCE_REQUIRED'):p.start(deadline_ns=100)
  p.device.command.assert_not_called()
 def test_invalid_domain_no_activity_dispatch(self):
  self.data['domain']['candidateSHA256']='f'*64
  p=N.ProductNativeProbe09.__new__(N.ProductNativeProbe09);p.device=NS(root=Path('/mock'),command=Mock());p.application_domain_ref=self.ref('domain');p.manifest=self.m
  with self.originals():
   with self.assertRaises(ValueError):p.start(deadline_ns=100)
  p.device.command.assert_not_called()
 def test_status_before_domain_no_broadcast(self):
  p=N.ProductNativeProbe09.__new__(N.ProductNativeProbe09);p.application_domain_ref=None;p.device=NS(command=Mock())
  with self.assertRaisesRegex(ValueError,'APPLICATION_DOMAIN_REQUIRED'):p.status(deadline_ns=100)
  p.device.command.assert_not_called()
 def test_candidate_mismatch(self):
  self.data['domain']['candidateSHA256']='c'*64
  with self.assertRaises(ValueError):self.verify()
 def test_wrong_apk(self):
  self.data['domain']['APKSHA256']='c'*64
  with self.assertRaises(ValueError):self.verify()
 def test_wrong_private_original(self):
  row,argv,remote,raw=self.commands['private'];self.commands['private']=(row,argv,remote,b'/data/user/10/other\n')
  with self.assertRaises(ValueError):self.verify()
 def test_running_package_refused(self):
  row,argv,remote,raw=self.commands['cold'];self.commands['cold']=(row,argv,remote,b'RUNNING\n')
  with self.assertRaises(ValueError):self.verify()
 def test_installed_path_command_cannot_be_relabelled(self):
  row,argv,remote,raw=self.commands['path'];self.commands['path']=(row,argv,['pm','path','other'],raw)
  with self.assertRaises(ValueError):self.verify()
 def test_reset_claim_refused(self):
  self.data['domain']['noInstallClearReset']=False
  with self.assertRaises(ValueError):self.verify()
 def test_legacy_branch_is_still_used(self):
  self.data['domain'].pop('bindingKind');self.data['domain']['nativeLifecycleResumeH13']=True
  with self.originals(),patch('aeris_runtime.reconcile_h13.verify_resume_domain',return_value={'legacyVerifier':'RESULT_NOT_DOMAIN'})as old:
   self.assertEqual(D.verify(Path('/mock'),self.ref('domain'),self.m)['nativeLifecycleResumeH13'],True);old.assert_called_once()
 def test_bind_existing_receipt_before_any_activity(self):
  def save(name,v):self.data['bound']=v;return self.ref('bound')
  def private(args,**kwargs):self.assertEqual(args,['shell','run-as',P,'pwd','-P']);return('/data/user/0/'+P+'\n').encode()
  d=NS(root=Path('/mock'),serial='emulator-5582',_cold_absence=lambda n:self.ref('cold'),package_presence=lambda **kw:{'classification':'PRESENT'},last_presence_ref=self.ref('presence'),_installed_sha=lambda *args:(self.ref('path'),self.ref('apk')),command=private,last_command_ref=self.ref('private'),store=NS(receipt=save));probe=NS(application_domain_ref=None,latest=None);owner=NS(manifest=self.m,digest=self.digest)
  with self.originals():ref=D.bind_existing(owner,{'device':d,'native':probe},deadline_ns=100)
  self.assertEqual(probe.application_domain_ref,ref);self.assertIsNone(probe.application_domain['installRef'])
 def test_double_bind_refused(self):
  with self.assertRaisesRegex(ValueError,'ONE_BIND'):D.bind_existing(NS(),{'native':NS(application_domain_ref={'id':'old'}),'device':NS()},deadline_ns=100)
if __name__=='__main__':unittest.main()
