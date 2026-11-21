"""Actual original readonly device grammars remain authoritative for prepared UI."""
from pathlib import Path
import ast,importlib.util,json,os,signal,unittest
from unittest.mock import patch
B=Path(__file__).resolve().parent;s=importlib.util.spec_from_file_location('ui08_held_tests',B/'test-ui-dispatch08.py');OLD=importlib.util.module_from_spec(s);s.loader.exec_module(OLD)
from planning.betarc01.diagnostics.package_device01 import ReadOnlyPackageDevice,need,PACKAGE
from aeris_runtime.installclosure_h4 import safe_code_path
N=OLD.N;A=OLD.A

def original_class(script,name):
 tree=ast.parse((B/script).read_bytes());node=next(n for n in ast.walk(tree)if isinstance(n,ast.ClassDef)and n.name==name)
 env={'ReadOnlyPackageDevice':ReadOnlyPackageDevice,'safe_code_path':safe_code_path,'need':need,'PACKAGE':PACKAGE};exec(compile(ast.Module(body=[node],type_ignores=[]),str(B/script),'exec'),env);return env[name]
class Policy(OLD.Dispatch):
 def test_original_readonly_sdk_and_forensic_policy_refuse_prepared_before_sequence(self):
  SDK=original_class('sdk.py','ColdBootDeviceH4');Forensic=original_class('forensic.py','CaptureDeviceH10');base=json.loads((OLD.R/'evidence/betarc01/m1105/reports/forensic-capture-h10.json').read_bytes())['baseAPK']
  for cls in(ReadOnlyPackageDevice,SDK,Forensic):
   d=cls(self.d.adb,self.d.serial,self.d.root,now=self.clock,budget=self.b,observer_tag='AERIS_PRODUCT_STATUS');d.live_check=lambda:None
   if hasattr(d,'bind'):d.bind(base)
   self.ui.device=d;self.case['device']=d;before=self.b.snapshot()['counters']['commands']
   with self.assertRaisesRegex(ValueError,'NOT_FIXED_READ_COMMAND'):d.command(['shell','input','tap','1008','566'],deadline_ns=self.clock()+3_000_000_000,maximum_bytes=64,dispatch_deadline_ns=self.clock()+100_000_000)
   self.assertEqual(self.b.snapshot()['counters']['commands'],before)
   c=N.PreparedNavigation(d,'TAP:compile',self.ui.navigation_binding,'tap');primary=None
   try:
    with self.assertRaisesRegex(ValueError,'NOT_FIXED_READ_COMMAND')as cm:c.select(intent=c.intent,binding=self.ui.navigation_binding(),started=self.clock(),received=self.clock(),age=30,raw=b'original',args=['shell','input','tap','1008','566'])
    primary=cm.exception
   finally:c.close(primary)
   self.assertEqual(d.sequence,0);self.assertFalse(self.spawn);self.assertFalse(c.consumed);self.assertEqual(self.b.snapshot()['counters']['commands'],before+1);self.assertFalse(self.b.snapshot()['inFlight'])
 def test_policy_refusal_between_selection_and_dispatch_spends_no_second_credit(self):
  c=self.prepare();self.select(c);primary=ValueError('ORIGINAL_POLICY_CHANGED')
  try:
   with c.retain():
    self.ui.event('TAP_ORIGINAL_OBSERVATION',{'sourceMock':True});c.retained=True
    with patch.object(self.d,'_command_bound',side_effect=primary),self.assertRaises(ValueError)as cm:self.dispatch(c)
    self.assertIs(cm.exception,primary)
  finally:c.close(primary)
  self.assertFalse(c.consumed);self.assertEqual(self.d.sequence,0);self.assertFalse(self.spawn);self.assertEqual(self.b.snapshot()['counters']['commands'],1)
 def test_invalid_original_output_bounds_refused_at_selection(self):
  for bound in(True,False,None,0,-1,65,131072,1.0,'64'):
   c=self.prepare();primary=None
   try:
    with patch.object(self.d,'_command_bound',return_value=bound),self.assertRaisesRegex(ValueError,'ORIGINAL_DEVICE_OUTPUT_BOUND64')as cm:self.select(c)
    primary=cm.exception
   finally:c.close(primary)
  self.assertEqual(self.d.sequence,0);self.assertFalse(self.spawn);self.assertEqual(self.b.snapshot()['counters']['commands'],9);self.assertFalse(self.b.snapshot()['inFlight'])
 def test_invalid_original_output_bounds_refused_at_dispatch(self):
  for bound in(True,None,0,-1,65,64.0):
   c=self.prepare();self.select(c);primary=None
   try:
    with c.retain():
     c.retained=True
     with patch.object(self.d,'_command_bound',return_value=bound),self.assertRaisesRegex(ValueError,'ORIGINAL_DEVICE_OUTPUT_BOUND64')as cm:self.dispatch(c)
     primary=cm.exception
   finally:c.close(primary)
  self.assertEqual(self.d.sequence,0);self.assertFalse(self.spawn);self.assertEqual(self.b.snapshot()['counters']['commands'],6);self.assertFalse(self.b.snapshot()['inFlight'])
 def test_capture_honors_tighter_original_policy_bound(self):
  class Seventeen(OLD.Child):
   def __init__(child,*args,**kwargs):
    super().__init__(*args,**kwargs);child.stdout.close();r,w=os.pipe();os.write(w,b'x'*17);os.close(w);child.stdout=os.fdopen(r,'rb',buffering=0)
  c=self.prepare()
  with patch.object(self.d,'_command_bound',return_value=64):self.select(c)
  try:
   with c.retain():
    c.retained=True
    with patch.object(self.d,'_command_bound',return_value=16),patch.object(A.subprocess,'Popen',Seventeen),self.assertRaisesRegex(ValueError,'OVERSIZED_PREFIX'):self.dispatch(c)
  finally:c.close()
  self.assertEqual(self.d.sequence,1);self.assertEqual(self.b.snapshot()['counters']['commands'],1);self.assertEqual(self.d.last_command['stdoutRef']['bytes'],17);self.assertFalse(self.d.last_command['captureComplete'])
 def test_larger_later_bound_cannot_refund_or_widen_selected_capture(self):
  c=self.prepare()
  with patch.object(self.d,'_command_bound',return_value=16):self.select(c)
  original=self.d._command
  try:
   with c.retain():
    c.retained=True
    with patch.object(self.d,'_command_bound',return_value=64),patch.object(self.d,'_command',wraps=original)as cmd:self.dispatch(c)
    self.assertEqual(cmd.call_args.kwargs['maximum_bytes'],16)
  finally:c.close()
  self.assertEqual(self.d.sequence,1);self.assertEqual(self.b.snapshot()['counters']['commands'],1)
if __name__=='__main__':signal.alarm(45);unittest.main(verbosity=2)
