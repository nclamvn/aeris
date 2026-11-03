"""Bounded owned-process models and exact selected close boundaries, no SDK actor."""
from pathlib import Path
import ast,contextlib,copy,hashlib,importlib.util,json,os,shutil,sys,time,unittest
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
B=Path(__file__).resolve().parent;ROOT=B.parents[2];sys.dont_write_bytecode=True;sys.path[:0]=[str(B/'source'),str(ROOT)];os.environ.update(AERIS_REPOSITORY_ROOT=str(ROOT),AERIS_CANDIDATE_SHA256='a'*64)
from aeris_runtime import sdk_shutdown05 as S,emulator as E,product_runtime as P,ipc_trace10 as I,release_plan_h13 as R,history_storage as HS,cleanup as C
spec=importlib.util.spec_from_file_location('old_admission04_tests',B/'test-admission04.py');OLD=importlib.util.module_from_spec(spec);spec.loader.exec_module(OLD)
class AdmissionRegression(OLD.Admission):test_current_roles_history_and_prior_scope=None
class CRegression(OLD.CRegression):pass
class Clock:
 def __init__(self):self.t=10**12
 def __call__(self):self.t+=1000000;return self.t
class Child:
 def __init__(self,args,pid=48592):self.pid=pid;self.args=args;self.returncode=None
 def poll(self):return self.returncode
 def wait(self,timeout=None):self.returncode=0;return 0

class Shutdown(unittest.TestCase):
 def setUp(self):
  self.scratch=ROOT/('.shutdown05-'+os.urandom(3).hex());self.root=self.scratch/'g201';self.root.mkdir(parents=True);self.adb=self.root/'adb-mock';self.adb.write_bytes(b'NO_REAL_ADB');self.sha=hashlib.sha256(self.adb.read_bytes()).hexdigest();self.spec={'ADB':str(self.adb),'argv':['SOURCE_MOCK_NO_SDK'],'prerequisites':{'adb':{'path':str(self.adb),'sha256':self.sha}}};self.child=Child(self.spec['argv']);self.clock=Clock();self.receipt={'forcedDisposal':False};self.commands=[];self.checks=[]
 def tearDown(self):shutil.rmtree(self.scratch)
 def capture(self,budget,owner,argv,**kwargs):
  self.commands.append(argv);kwargs['check_live']();self.checks.append(True)
  if argv[-1]=='get-serialno':out=b'emulator-5582\n'
  elif argv[0]=='ps':out=b'Tue Nov  3 18:50:52 2026\n'
  elif argv[0]=='/usr/sbin/lsof':out=b'p48592\ncqemu\nf23\nn127.0.0.1:5582\n'
  elif argv[-2:]==['emu','kill']:out=S.ACKS[0]
  else:raise AssertionError('UNEXPECTED_FIXED_COMMAND')
  return {'stdout':out,'stderr':b'','exit':0,'captureComplete':True,'failure':None,'pid':90000}
 def request(self,capture=None,check=None):
  with patch.object(S,'capture_command',side_effect=capture or self.capture):return S.request_stop(self.child,'Tue Nov  3 18:50:52 2026',self.spec,NS(operation=lambda*v:contextlib.nullcontext()),self.root/'guardian',check or(lambda:None),self.clock.t+25_000_000_000,self.receipt,adb_sha=self.sha,now=self.clock)
 def complete(self):
  self.request();self.receipt.update(SDKExit=0,SDKExitObservedHostNs=self.clock());return self.receipt
 def fixture(self):
  historical=json.loads((ROOT/'evidence/betarc01/m1301/guardian/closure.json').read_bytes());self.clock.t=historical['managedBefore']['hostNs']+1000000;stop=self.complete();guardpid=48472;launch={'pid':self.child.pid,'processStart':'Tue Nov  3 18:50:52 2026','guardianPID':guardpid,'guardianSourceSHA256':'b'*64};manifest={'sourceSHA256':{'aeris_runtime/emulator.py':'b'*64}}
  for d in('guardian','diagnostics/guardian-process'):(self.root/d).mkdir(parents=True,exist_ok=True)
  for n,raw in [('guardian/console.txt',b'SOURCE_MOCK_CONSOLE'),('guardian/health-audit.bin',(ROOT/'evidence/betarc01/m1301/guardian/health-audit.bin').read_bytes()),('diagnostics/guardian-process/stdout',b''),('diagnostics/guardian-process/stderr',b'')]: (self.root/n).write_bytes(raw)
  (self.root/'guardian/power-helper-launch.json').write_bytes((ROOT/'evidence/betarc01/m1301/guardian/power-helper-launch.json').read_bytes())
  caps={n:{'path':str(self.root/'diagnostics/guardian-process'/n),'bytes':0,'captureComplete':True,'failure':None}for n in('stdout','stderr')};physical={'format':'aeris-diagnostic-child-close','version':3,'pid':guardpid,'exit':0,'capture':caps};before={'hostNs':stop['startedHostNs']-1,'nonaccepting':True,'inventory':{'failure':None}};after={'hostNs':stop['SDKExitObservedHostNs']+1,'nonaccepting':True,'inventory':{'failure':None}};start=stop['startedHostNs']-2_000_000_000;sync={'format':'aeris-h4-guarded-guest-sync','version':1,'argv':[self.spec['ADB'],'-s','emulator-5582','shell','sync'],'startedHostNs':start,'finishedHostNs':start+1,'deadlineHostNs':start+2_000_000_000,'exit':0,'captureComplete':True,'failure':None,'stdoutHex':'','stderrHex':'','status':'BARRIER_OBSERVED_NOT_STORAGE_CERTIFICATION','flightAcceptance':False,'freshBootQualificationStillRequired':True};audit={'path':str(self.root/'guardian/health-audit.bin'),'bytes':len(b'SOURCE_MOCK_AUDIT'),'sha256':S.digest(b'SOURCE_MOCK_AUDIT'),'pendingRows':0,'producedSeq':1,'committedSeq':1,'durablyDrained':True};before=copy.deepcopy(historical['managedBefore']);after=copy.deepcopy(historical['managedAfter']);audit=copy.deepcopy(historical['health']['audit']);audit['path']=str(self.root/'guardian/health-audit.bin');before['auditRef']['path']=after['auditRef']['path']=audit['path'];health={'durablyDrained':True,'failure':None,'audit':audit,'managedBefore':before,'managedAfter':after};g={'exit':0,'failure':None,'exceptionalPhysicalDisposal':False,'cleanupNotes':[],'durablyDrained':True,'APStarted':False,'flightAcceptance':False,'flightCommands':0,'managedBefore':before,'managedAfter':after,'health':health,'guestSyncH4':sync,'SDKStop':stop,'outputCapture':{'stdout':{'path':str(self.root/'guardian/console.txt'),'bytes':len(b'SOURCE_MOCK_CONSOLE'),'captureComplete':True,'failure':None}}}
  for name,value in [('guardian/closure.json',g),('guardian/launch.json',launch),('diagnostics/guardian-process/close.json',physical),('diagnostics/guardian-process/launch.json',{'pid':guardpid,'argv':[]})]:(self.root/name).write_bytes(S.encoded(value))
  return physical,g,manifest
 def test_one_exact_command_and_finite_ack_forms(self):
  self.complete();self.assertEqual(sum(a[-2:]==['emu','kill']for a in self.commands),1);self.assertEqual(len(self.commands),5);self.assertEqual(len(self.checks),5);self.assertTrue(S.verify_stop(self.receipt,{'pid':48592,'processStart':'Tue Nov  3 18:50:52 2026'},self.spec,'a'*64))
  for ack in S.ACKS:self.receipt['queries'][-1]['stdoutHex']=ack.hex();self.assertTrue(S.verify_stop(self.receipt,{'pid':48592,'processStart':'Tue Nov  3 18:50:52 2026'},self.spec,'a'*64))
 def test_ownership_or_source_mismatch_dispatches_no_kill(self):
  for mode in('pid','listener','serial','start','argv','adb'):
   with self.subTest(mode=mode):
    self.commands=[];self.receipt={'forcedDisposal':False};self.child=Child(self.spec['argv']);self.clock=Clock();self.spec['prerequisites']['adb']['sha256']=self.sha
    if mode=='argv':self.child.args=['FOREIGN']
    if mode=='adb':self.spec['prerequisites']['adb']['sha256']='f'*64
    def bad(*args,**kwargs):
     value=self.capture(*args,**kwargs);argv=args[2]
     if mode=='pid'and argv[0]=='/usr/sbin/lsof':value['stdout']=b'p1\ncforeign\nf23\nn127.0.0.1:5582\n'
     if mode=='listener'and argv[0]=='/usr/sbin/lsof':value['stdout']=b'p48592\ncqemu\nf23\nn*:5582\n'
     if mode=='serial'and argv[-1]=='get-serialno':value['stdout']=b'emulator-5554\n'
     if mode=='start'and argv[0]=='ps':value['stdout']=b'OTHER_START\n'
     return value
    with self.assertRaises(RuntimeError):self.request(bad)
    self.assertFalse(any(a[-2:]==['emu','kill']for a in self.commands))
 def test_partial_ko_timeout_and_late_request_never_retry(self):
  for mode in('empty','partial','KO','timeout','late'):
   self.commands=[];self.receipt={'forcedDisposal':False};self.clock=Clock()
   def bad(*args,**kwargs):
    value=self.capture(*args,**kwargs)
    if args[2][-2:]==['emu','kill']:
     if mode=='timeout':value['failure']=TimeoutError('ORIGINAL_COMMAND_TIMEOUT')
     elif mode=='late':self.clock.t+=3_000_000_000
     else:value['stdout']={'empty':b'','partial':b'OK: killing','KO':b'KO: unknown\r\n'}[mode]
    return value
   with self.assertRaises((RuntimeError,TimeoutError)):self.request(bad)
   self.assertEqual(sum(a[-2:]==['emu','kill']for a in self.commands),1);self.assertEqual(self.receipt['status'],'FAILED_NOT_NORMAL_ACCEPTANCE')
 def test_deadline_cannot_restart_after_slow_ownership_query(self):
  def slow(*args,**kwargs):value=self.capture(*args,**kwargs);self.clock.t+=25_000_000_000;return value
  with self.assertRaises(RuntimeError):self.request(slow)
  self.assertFalse(any(a[-2:]==['emu','kill']for a in self.commands))
 def test_closing_health_failure_stays_primary_without_command_retry(self):
  original=RuntimeError('ORIGINAL_CLOSING_HEALTH')
  def failed():raise original
  with self.assertRaises(RuntimeError)as raised:self.request(check=failed)
  self.assertIs(raised.exception,original);self.assertEqual(self.commands,[]);self.assertEqual(self.receipt['status'],'FAILED_NOT_NORMAL_ACCEPTANCE')
 def test_normal_cold_proof_and_missing_tampered_negative_models(self):
  physical,g,manifest=self.fixture();self.assertTrue(S.normal_close(self.root,physical,'a'*64,manifest,spec=self.spec)['normalSDKAndGuardianExitZero'])
  for field,value in [('exit',-6),('failure','SDK_CRASH'),('managedBefore',None),('guestSyncH4',None),('outputCapture',None),('SDKStop',None)]:
   bad=copy.deepcopy(g);bad[field]=value;(self.root/'guardian/closure.json').write_bytes(S.encoded(bad))
   with self.assertRaises((RuntimeError,TypeError,AttributeError)):S.normal_close(self.root,physical,'a'*64,manifest,spec=self.spec)
  (self.root/'guardian/closure.json').write_bytes(S.encoded(g));g['health']['audit']['sha256']='c'*64;(self.root/'guardian/closure.json').write_bytes(S.encoded(g))
  with self.assertRaises(RuntimeError):S.normal_close(self.root,physical,'a'*64,manifest,spec=self.spec)
 def test_strict_receipt_types_exit_order_and_original_census_join(self):
  physical,g,manifest=self.fixture();original=copy.deepcopy(g)
  for mutate in(lambda v:v['SDKStop'].update(version=True),lambda v:v['SDKStop'].update(requestAttempts=1.0),lambda v:v['SDKStop'].update(SDKExitObservedHostNs=v['SDKStop']['queries'][-1]['finishedHostNs']-1),lambda v:v['managedBefore']['inventory']['counters'].update(metadataBytes=1),lambda v:v['managedAfter']['auditRef'].update(sha256='f'*64)):
   value=copy.deepcopy(original);mutate(value);(self.root/'guardian/closure.json').write_bytes(S.encoded(value))
   with self.assertRaises((RuntimeError,ValueError)):S.normal_close(self.root,physical,'a'*64,manifest,spec=self.spec)
 def test_post_stop_census_cannot_be_backdated_as_before_and_clocks_are_typed(self):
  physical,g,manifest=self.fixture();original=copy.deepcopy(g);graft=copy.deepcopy(g['managedAfter']);graft['hostNs']=g['managedBefore']['hostNs'];g['managedBefore']=graft;g['health']['managedBefore']=copy.deepcopy(graft);(self.root/'guardian/closure.json').write_bytes(S.encoded(g))
  with self.assertRaisesRegex(RuntimeError,'CENSUS_ORIGINAL_TIME_ORDER'):S.normal_close(self.root,physical,'a'*64,manifest,spec=self.spec)
  for phase,key in [('managedBefore','startedHostNs'),('managedAfter','completedHostNs'),('managedBefore','barrierHostNs'),('managedAfter','hostNs')]:
   for value in(True,1.0):
    bad=copy.deepcopy(original);target=bad[phase]if key=='hostNs'else bad[phase]['auditRef']if key=='barrierHostNs'else bad[phase]['inventory'];target[key]=value;bad['health'][phase]=copy.deepcopy(bad[phase]);(self.root/'guardian/closure.json').write_bytes(S.encoded(bad))
    with self.assertRaises(RuntimeError):S.normal_close(self.root,physical,'a'*64,manifest,spec=self.spec)
  bad=copy.deepcopy(original);bad['managedBefore']['inventory']['counters']['registeredRawAllocatedBytes']=False;bad['health']['managedBefore']=copy.deepcopy(bad['managedBefore']);(self.root/'guardian/closure.json').write_bytes(S.encoded(bad))
  with self.assertRaisesRegex(RuntimeError,'CENSUS_ORIGINAL_KIND3_JOIN'):S.normal_close(self.root,physical,'a'*64,manifest,spec=self.spec)
 def selected_finally(self,*,sdk_exit=0,earlier_failure=False):
  tree=ast.parse(Path(E.__file__).read_text());run=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='run');block=next(n.finalbody for n in run.body if isinstance(n,ast.Try)and n.finalbody);events=[];writes={};self.clock=Clock();self.child=Child(self.spec['argv']);real_stop=S.request_stop
  def command(*args,**kwargs):
   result=self.capture(*args,**kwargs)
   if args[2][-2:]==['emu','kill']:events.append('kill');self.child.returncode=sdk_exit
   return result
  def closing():events.append('closing-check')
  def quiesce():events.append('quiesce');health.managed_closing=True;return {'hostNs':self.clock(),'nonaccepting':True}
  def close_health():events.append('audit');return {'durablyDrained':True,'failure':None}
  health=NS(managed_closing=False,threads=[None,None,NS(is_alive=lambda:False)],check=lambda:None,closing_check=closing,latch=lambda e:e,begin_managed_close=quiesce,final_managed_census=lambda:(events.append('census')or{}),close=close_health,power_trace=NS(snapshot=lambda:{}),audit=NS(trace=NS(snapshot=lambda:{})))
  failure=RuntimeError('ORIGINAL_ENDPOINT_FAILURE')
  def drain():
   events.append('drain')
   if earlier_failure:raise failure
  server=NS(close=drain,flush_trace=lambda b:None);output=NS(close=lambda:(events.append('EOF')or{}));budget=NS(operation=lambda*v:contextlib.nullcontext(),write=lambda o,p,raw,**k:writes.update({Path(p).name:json.loads(raw)}))
  def sync(*args):events.append('sync');return {'status':'BARRIER_OBSERVED_NOT_STORAGE_CERTIFICATION'}
  def force(pid,sig):events.append('forced-signal');self.child.returncode=-15
  namespace=dict(E.__dict__);namespace.update(child=self.child,health=health,server=server,output=output,budget=budget,root=self.root/'guardian',spec=self.spec,adb=self.spec['ADB'],sdk_process_start='Tue Nov  3 18:50:52 2026',primary=None,failure=None,FAILED_DISPOSAL=False,guard=None,timing=NS(snapshot=lambda:{}),startup_budget_capture=lambda:{'status':'STARTUP_ADMITTED'},ADB_EXECUTABLE_SHA256=self.sha)
  from aeris_runtime import guest_sync_h4
  with patch.object(E,'ADB_EXECUTABLE_SHA256',self.sha),patch.object(guest_sync_h4,'guardian_sync',side_effect=sync),patch.object(E.time,'monotonic_ns',side_effect=self.clock),patch.object(E.os,'killpg',side_effect=force),patch.object(S,'capture_command',side_effect=command),patch.object(S,'request_stop',side_effect=lambda*a,**k:real_stop(*a,**k,now=self.clock)):
   function=ast.FunctionDef(name='actual_close',args=ast.arguments(posonlyargs=[],args=[ast.arg(arg='primary'),ast.arg(arg='failure')],kwonlyargs=[],kw_defaults=[],defaults=[]),body=block+[ast.Return(value=ast.Call(func=ast.Name(id='locals',ctx=ast.Load()),args=[],keywords=[]))],decorator_list=[],type_params=[])
   exec(compile(ast.fix_missing_locations(ast.Module(body=[function],type_ignores=[])),'actual_guardian_finally','exec'),namespace);namespace.update(namespace['actual_close'](None,None))
  return events,writes,namespace,failure
 def test_actual_guardian_close_order_ack_does_not_accept_abort(self):
  for code in(0,-6):
   events,writes,ns,_=self.selected_finally(sdk_exit=code);order=[events.index(x)for x in('sync','drain','quiesce','kill','EOF','census','audit')];self.assertEqual(order,sorted(order));self.assertIn('closing-check',events);g=writes['closure.json'];self.assertEqual(g['SDKStop']['SDKExit'],code)
   if code==0:self.assertIsNone(g['failure']);self.assertFalse(g['SDKStop']['forcedDisposal'])
   else:self.assertIn('SDK_EXIT_NONZERO',g['failure']);self.assertTrue(g['SDKStop']['forcedDisposal']);self.assertIsNotNone(ns['primary'])
 def test_actual_earlier_close_failure_blocks_graceful_dispatch(self):
  events,writes,ns,original=self.selected_finally(earlier_failure=True);self.assertNotIn('kill',events);self.assertIn('forced-signal',events);self.assertIs(ns['primary'],original);self.assertTrue(writes['closure.json']['SDKStop']['forcedDisposal'])
 def owner(self,physical,manifest):
  owner=P.WorkbenchRuntime.__new__(P.WorkbenchRuntime);owner.root=self.root;owner.digest='a'*64;owner.manifest=manifest;owner.spec=self.spec;owner.budget=None;owner.closed=False;owner.case={'closed':True};owner.disk_observer=None;owner.health=lambda:None;owner.persist_check_metrics=lambda:None
  process=Child(['NO_GUARDIAN_ACTOR'],pid=physical['pid']);process.send_signal=Mock();job=NS(process=process,wait=Mock(side_effect=lambda deadline:(setattr(process,'returncode',physical['exit'])or physical)));owner.guardian=job;return owner
 def test_actual_normal_owner_rejects_nonzero_and_never_redisposes(self):
  physical,g,manifest=self.fixture();physical['exit']=1;g['exit']=-6;g['failure']='SDK_EXIT_NONZERO_NOT_NORMAL_CLOSURE:-6';(self.root/'diagnostics/guardian-process/close.json').write_bytes(S.encoded(physical));(self.root/'guardian/closure.json').write_bytes(S.encoded(g));owner=self.owner(physical,manifest)
  with patch.object(I,'flush_clients',return_value=None):
   with self.assertRaisesRegex(RuntimeError,'GUARDIAN_EXIT_NONZERO')as raised:owner.close_guardian()
   primary=raised.exception;self.assertTrue(owner.closed);result=owner.close_guardian(failed=True);self.assertEqual(result['physicalClose']['exit'],1);self.assertEqual(owner.guardian.wait.call_count,1);self.assertEqual(owner.guardian.process.send_signal.call_count,1)
   with self.assertRaises(RuntimeError)as repeated:owner.close_guardian()
   self.assertIs(repeated.exception,primary)
   # Execute the actual SDK normal-close then terminal-write source statements.
   tree=ast.parse((B/'sdk.py').read_text());main=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='main');body=next(n.body for n in main.body if isinstance(n,ast.Try));index=next(i for i,n in enumerate(body)if isinstance(n,ast.Assign)and isinstance(n.value,ast.Call)and getattr(n.value.func,'attr',None)=='close_guardian');owner.write=Mock();summary=Mock()
   with self.assertRaises(RuntimeError):exec(compile(ast.Module(body=body[index:index+2],type_ignores=[]),'actual_sdk_normal_terminal_order','exec'),{'owner':owner,'terminal_summary':summary})
   owner.write.assert_not_called();summary.assert_not_called()
 def test_actual_normal_owner_zero_is_required_and_diagnostic_fault_preserves_primary(self):
  physical,g,manifest=self.fixture();owner=self.owner(physical,manifest)
  with patch.object(I,'flush_clients',return_value=None):self.assertTrue(owner.close_guardian()['normalSDKAndGuardianExitZero'])
  owner=self.owner({**physical,'exit':1},manifest);owner.persist_check_metrics=Mock(side_effect=OSError('SECONDARY_STORAGE'))
  with patch.object(I,'flush_clients',return_value=None):
   with self.assertRaisesRegex(RuntimeError,'GUARDIAN_EXIT_NONZERO')as raised:owner.close_guardian()
  self.assertTrue(any('SECONDARY_STORAGE'in n for n in raised.exception.__notes__));self.assertTrue(owner.closed)
 def test_current_finite_roles_history(self):
  self.assertEqual(R.sdk_slots(),('m1401','m1402'));self.assertEqual(len(R.plan()['roles']),18);self.assertFalse(R.plan()['historicalMeasurement']['qualification']);self.assertEqual(len(HS.history_roots(ROOT/'evidence/betarc01')),26)
  for n in('m1301','m1302','m1201','m1001'):
   with self.assertRaises(ValueError):R.role_for_slot(n)

if __name__=='__main__':unittest.main()
