from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
import os,sys,tempfile,json,hashlib,unittest
R=Path(__file__).resolve().parents[2];sys.path[:0]=[str(R/'planning/betaandroid01/runtime/source'),str(R)];os.environ['AERIS_REPOSITORY_ROOT']=str(R)
from aeris_runtime import domain_forensic as F
from planning.betaandroid01.fresh import runner as P
class Capture(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory(prefix='codex-tmp-domain-',dir=R/'planning/betaandroid05');self.case=Path(self.temp.name);self.root=self.case/'android-api';self.root.mkdir();self.path=self.case/F.NAMES[0];self.path.write_bytes(b'CAPTURE_VALIDATOR_MOCK_ONLY');self.device=NS(adb='/mock/adb');self.raw=self.path.read_bytes();self.r={'path':str(self.path),'captureComplete':True,'failure':None,'exit':0,'fullOriginalFiles':True,'cleanupErrors':[],'exportReservationRetained':False,'bytesRetained':len(self.raw),'bytesAcceptedByWriter':len(self.raw),'bytesObservedLowerBound':len(self.raw),'stderrRef':{'id':'stderr'},'argvRef':{'id':'argv'}};self.v={'path':str(self.path),'bytes':len(self.raw),'sha256':hashlib.sha256(self.raw).hexdigest(),'captureReceiptRef':{'id':'capture'}};self.args=[self.device.adb,'-s','emulator-5582',*P.TAR];self.stderr=b''
 def tearDown(self):self.temp.cleanup()
 def check(self):
  def read(root,ref):return self.stderr if ref['id']=='stderr'else json.dumps(self.args if ref['id']=='argv'else self.r).encode()
  with patch.object(F,'read_ref',read),patch.object(F,'read_receipts',return_value=[self.r]):return F.capture(self.root,self.v,self.device,0)
 def test_capture_originals_and_fixed_argv(self):self.assertEqual(self.check()['exit'],0)
 def test_incomplete_capture_rejected(self):
  self.r['captureComplete']=False
  with self.assertRaises(ValueError):self.check()
 def test_failed_capture_rejected(self):
  self.r['exit']=1
  with self.assertRaises(ValueError):self.check()
 def test_nonempty_stderr_rejected(self):
  self.stderr=b'error'
  with self.assertRaises(ValueError):self.check()
 def test_wrong_export_args_rejected(self):
  self.args[3]='shell'
  with self.assertRaises(ValueError):self.check()
 def test_different_byte_sha_rejected(self):
  self.path.write_bytes(b'CHANGED')
  with self.assertRaises(ValueError):self.check()
 def test_retained_unknown_reservation_refused(self):
  self.r['exportReservationRetained']=True
  with self.assertRaises(ValueError):self.check()
if __name__=='__main__':unittest.main()
