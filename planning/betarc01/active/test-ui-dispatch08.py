"""Real command/budget/UI composition with bounded pipe doubles, no ADB actor."""
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
import base64,copy,contextlib,hashlib,io,json,math,os,signal,sys,tarfile,tempfile,threading,unittest
B=Path(__file__).resolve().parent;R=B.parents[2];os.environ['AERIS_REPOSITORY_ROOT']=str(R);sys.dont_write_bytecode=True;sys.path[:0]=[str(B/'source'),str(R)]
from aeris_runtime import android as A,navigation08 as N,metadata_budget as M,public_ui_workload as U,current_state08 as C,release_plan_h13 as P,reconcile_h13 as REC
from aeris_runtime.once_reader import read_receipts
class Clock:
 def __init__(self):self.n=1_000_000_000
 def __call__(self):return self.n
 def add(self,ms):self.n+=int(ms*1e6)
class Child:
 def __init__(self,*args,**kwargs):
  self.pid=12345;self.returncode=0
  def pipe():
   r,w=os.pipe();os.close(w);return os.fdopen(r,'rb',buffering=0)
  self.stdout=pipe();self.stderr=pipe()
 def poll(self):return self.returncode
 def wait(self,timeout=None):return self.returncode
 def terminate(self):self.returncode=-15
 def kill(self):self.returncode=-9
class Response:
 status=200
 def __init__(self,raw):self.raw=raw
 def __enter__(self):return self
 def __exit__(self,*args):pass
 def read(self,n):return self.raw[:n]
class Dispatch(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(prefix='ui08-owned-',dir=B);self.root=Path(self.tmp.name);self.clock=Clock();self.spawn=[]
  self.b=M.MetadataBudget(self.root/'budget',inventory=lambda:{'metadataBytes':0},free=lambda:100*2**30,mock=True);self.b.admit()
  self.d=A.AndroidDevice('/usr/bin/true','emulator-5582',self.root/'sessions/beta-rc01-ui08-mock/android-api',now=self.clock,budget=self.b,observer_tag='AERIS_PRODUCT_STATUS');self.d.live_check=lambda:None
  self.events=[];self.event_delay=0;self.raws=[]
  def write(name,value):
   self.events.append((name,copy.deepcopy(value)));self.b.write('external_task',self.root/'reports'/name,M.encoded(value));self.clock.add(self.event_delay);return {'path':name}
  self.owner=NS(digest='a'*64,write=write,persist_ui_failure=lambda v:write('ui-failure-final.json',v));self.case={'device':self.d,'native':NS(source='b'*64,last_ref=None),'context':{'run':'beta-rc01-ui08-mock','epoch':'e','boot':'b','operator':'pilot','generation':1}}
  def opener(request,timeout):
   o={'foreground':True,'platform':'ANDROID','nativeViewBinding':{'instance':'view','processEpoch':'process','sourceSHA256':'b'*64},'instance':'instance','viewport':{'w':1280,'h':716},'controls':{'compile':{'x':1008,'y':542,'w':286,'h':48,'visible':True,'enabled':True}}};raw=json.dumps({'ok':True,'observation':o,'observationAgeMs':30.515}).encode();self.raws.append((self.clock(),raw));self.clock.add(1);return Response(raw)
  self.ui=U.PublicUIDriver(self.owner,self.case,lambda:None,clock=self.clock,opener=opener);self.ui.geometry={'x':0,'y':24,'width':1280,'height':716};self.ui.geometry_epoch='process';self.ui.geometry_view_epoch='view'
  def popen(*args,**kwargs):self.spawn.append((self.clock(),args));return Child(*args,**kwargs)
  self.p=patch.object(A.subprocess,'Popen',popen);self.p.start();self.sleep=patch.object(U.time,'sleep',lambda seconds:self.clock.add(seconds*1000));self.sleep.start()
 def tearDown(self):self.sleep.stop();self.p.stop();self.tmp.cleanup()
 def prepare(self,kind='tap'):return N.PreparedNavigation(self.d,'TAP:compile',self.ui.navigation_binding,kind)
 def select(self,c,**kw):
  now=self.clock();return c.select(intent=c.intent,binding=self.ui.navigation_binding(),started=kw.get('started',now),received=kw.get('received',now),age=kw.get('age',30.515),raw=kw.get('raw',b'original'),args=kw.get('args',['shell','input','tap','1008','566']))
 def dispatch(self,c):return c.dispatch(list(c.args),intent=c.intent,binding=self.ui.navigation_binding(),deadline_ns=self.clock()+3_000_000_000)
 def test_real_ui_budget_composition_and_sequence_and_original_fsync(self):
  tick=self.b.tick;seen=[]
  def count(k):seen.append(k);return tick(k)
  with patch.object(self.b,'tick',count):self.ui.tap('compile');self.ui.tap('compile')
  self.assertEqual(seen,['commands','commands']);self.assertEqual(self.d.sequence,2);self.assertEqual([q['sequence']for q in read_receipts(self.d.root,'command')],[1,2]);self.assertEqual(len(self.spawn),2);self.assertEqual(self.b.snapshot()['counters']['commands'],2);self.assertFalse(self.b.snapshot()['inFlight'])
  events=[v['data']for _,v in self.events];self.assertTrue(all(e['preparation']['beforeFinalOriginalHTTP']for e in events));self.assertGreaterEqual(len(self.raws),4)
  for e,(when,_)in zip(events,self.spawn):self.assertLessEqual(when,e['actualDispatchDeadlineNs']);self.assertEqual(hashlib.sha256(base64.b64decode(e['originalHTTPResponseZlibBase64'])if False else __import__('zlib').decompress(base64.b64decode(e['originalHTTPResponseZlibBase64']))).hexdigest(),e['observationSHA256'])
 def test_slow_preparation_before_final_original_avoids_old_guard_expiry(self):
  reserve=self.b.reserve_lease
  def delayed(v):self.clock.add(168.130667);return reserve(v)
  before=self.clock()
  with patch.object(self.b,'reserve_lease',delayed):self.ui.tap('compile')
  event=self.events[0][1]['data'];self.assertGreater(event['requestStartedNs'],before+168_000_000);self.assertEqual(event['observationAgeMs'],30.515);self.assertEqual(event['actualDispatchDeadlineNs'],event['requestStartedNs']+169_485_000);self.assertEqual(len(self.spawn),1)
  # Same old selected observation would be stale after measured G107 interval.
  self.assertGreater(before+207_230_583,before+200_000_000)
 def test_delayed_original_retention_refuses_without_refresh_or_popen(self):
  self.event_delay=180
  with self.assertRaisesRegex(TimeoutError,'NAVIGATION_ACTUAL_DISPATCH200MS'):self.ui.tap('compile')
  self.assertFalse(self.spawn);self.assertEqual(len(self.raws),2);self.assertEqual(self.b.snapshot()['counters']['commands'],1);self.assertEqual(self.d.sequence,1);self.assertFalse(self.d.last_command['captureComplete']);self.assertIsNone(self.d.last_command['exit'])
  count=len(self.raws);self.ui.persist_failure(RuntimeError('primary'));self.assertEqual(len(self.raws),count);self.assertEqual(self.events[-1][1]['navigationDiagnostic']['observation']['ageMs'],30.515)
 def test_original_absolute_boundary_equal_pass_one_ns_late_refuse(self):
  for late in(0,1):
   c=self.prepare();end=self.select(c)
   try:
    with c.retain():
     c.retained=True;self.clock.n=end+late
     if late:
      with self.assertRaisesRegex(TimeoutError,'ACTUAL_DISPATCH200MS'):self.dispatch(c)
     else:self.dispatch(c)
   finally:c.close()
  self.assertEqual(len(self.spawn),1);self.assertEqual(self.d.sequence,2)
 def test_cancellation_spends_credit_not_command_sequence(self):
  c=self.prepare();c.close();self.assertEqual(self.b.snapshot()['counters']['commands'],1);self.assertEqual(self.d.sequence,0);self.assertFalse(self.b.snapshot()['inFlight']);self.ui.tap('compile');self.assertEqual(self.d.sequence,1);self.assertEqual(read_receipts(self.d.root,'command')[0]['sequence'],1)
 def test_no_nesting_no_foreign_thread_close_no_direct_dispatch_outside_lease(self):
  c=self.prepare();self.select(c)
  try:
   with self.assertRaisesRegex(ValueError,'ONE_OUTSTANDING'):self.prepare()
   with self.assertRaisesRegex(ValueError,'NO_NESTED_COMMAND'):self.d.command(['shell','input','tap','1','1'],deadline_ns=self.clock()+1)
   errors=[]
   def foreign():
    try:c.close()
    except BaseException as e:errors.append(str(e))
   t=threading.Thread(target=foreign);t.start();t.join();self.assertIn('OWNER_ONLY_CLOSE',errors[0]);self.assertIs(self.d._navigation08,c)
   with c.retain():c.retained=True
   with self.assertRaisesRegex(ValueError,'ACTIVE_EXACT_LEASE'):self.dispatch(c)
  finally:c.close()
 def test_wrong_binding_identity_source_intent_and_consumption_reuse(self):
  c=self.prepare();self.select(c)
  try:
   with c.retain():
    c.retained=True
    self.case['context']['boot']='foreign'
    with self.assertRaisesRegex(ValueError,'EXACT_SINGLE_USE'):self.dispatch(c)
    self.case['context']['boot']='b';self.dispatch(c)
    with self.assertRaisesRegex(ValueError,'EXACT_SINGLE_USE'):self.dispatch(c)
  finally:c.close()
 def test_malformed_observation_and_non_navigation_arguments(self):
  for kw in({'age':True},{'age':float('nan')},{'age':float('inf')},{'age':-1},{'age':201},{'started':True},{'received':1.5},{'raw':b'x'*65537},{'args':['shell','input','keyevent','HOME']},{'args':['shell','input','swipe','1','1','2','2','500']}):
   c=self.prepare()
   try:
    with self.assertRaises(ValueError):self.select(c,**kw)
   finally:c.close()
 def test_credit_counter_cap_and_prepare_failure_releases_bytes(self):
  primary=RuntimeError('CREDIT_FAILURE')
  with patch.object(self.b,'tick',side_effect=primary),self.assertRaises(RuntimeError)as cm:self.prepare()
  self.assertIs(cm.exception,primary);self.assertIsNone(self.d._navigation08);self.assertFalse(self.b.snapshot()['inFlight'])
 def test_popen_failure_keeps_original_and_no_retry(self):
  primary=OSError('MOCK_POPEN')
  with patch.object(A.subprocess,'Popen',side_effect=primary),self.assertRaises(OSError)as cm:self.ui.tap('compile')
  self.assertIs(cm.exception,primary);self.assertEqual(self.d.sequence,1);self.assertFalse(self.d.last_command['captureComplete']);self.assertFalse(self.b.snapshot()['inFlight'])
 def test_trace_failure_does_not_replace_original_dispatch_failure(self):
  self.event_delay=200
  with patch.object(N.StageTrace,'snapshot',side_effect=OSError('DIAGNOSTIC')):
   with self.assertRaisesRegex(TimeoutError,'ACTUAL_DISPATCH200MS'):self.ui.tap('compile')
  self.assertEqual(self.d.navigation08_diagnostic['diagnosticFailure'],'OSError')
 def test_existing_event_bound_optional_trace_omitted(self):
  self.d.navigation08_diagnostic={'large':'x'*10000};data={'original':'x'*32000};self.ui.event('BOUND',data);self.assertNotIn('large',self.events[-1][1].get('navigationDiagnostic',{}));self.assertEqual(self.events[-1][1]['data'],data)
 def test_actual_g107_clock_refusal_is_original_not_cause_inference(self):
  from aeris_runtime.once_reader import read_receipts
  event=json.loads((R/'evidence/betarc01/g107/reports/ui-workload-006.json').read_bytes());e=event['data'];row=read_receipts(R/'evidence/betarc01/g107/sessions/beta-rc01-native01/android-api','command')[-1]
  self.assertEqual(row['sequence'],33);self.assertEqual(row['startedHostNs']-e['actualDispatchDeadlineNs'],7_230_583);self.assertAlmostEqual(e['observationAgeMs']+(row['startedHostNs']-e['requestStartedNs'])/1e6,207.230583);self.assertIsNone(row['exit']);self.assertFalse(row['captureComplete'])
 def test_actual_old_command_reservation_expires_but_prepare_precedes_original(self):
  old=self.b.operation
  @contextlib.contextmanager
  def slow(claims):
   self.clock.add(180)
   with old(claims):yield
  start=self.clock();self.ui.event('TAP_ORIGINAL_OBSERVATION',{'originalMock':True})
  with patch.object(self.b,'operation',slow),self.assertRaisesRegex(TimeoutError,'ACTUAL_DISPATCH200MS'):self.d.command(['shell','input','tap','1008','566'],deadline_ns=self.clock()+3_000_000_000,maximum_bytes=64,dispatch_deadline_ns=start+169_485_000)
  self.assertFalse(self.spawn)
  reserve=self.b.reserve_lease
  def preparation(claims):self.clock.add(180);return reserve(claims)
  with patch.object(self.b,'reserve_lease',preparation):self.ui.tap('compile')
  self.assertEqual(len(self.spawn),1);self.assertEqual(self.d.sequence,2)
 def test_foreign_thread_retain_has_no_lease_or_byte_side_effect(self):
  c=self.prepare();self.select(c);before=self.b.snapshot();result=[]
  def foreign():
   try:
    with c.retain():result.append('YIELDED')
   except BaseException as error:result.append(str(error))
  t=threading.Thread(target=foreign);t.start();t.join();after=self.b.snapshot();self.assertNotIn('YIELDED',result);self.assertIn('EXACT_SINGLE_USE',result[0]);self.assertEqual(before,after);self.assertFalse(c.used);c.close()
 def test_exact_owned_swipe_250_has_single_credit_and_original_event(self):
  original=self.ui.opener
  def scroll(request,timeout):
   response=original(request,timeout);v=json.loads(response.raw);v['observation']['controls']['compile'].update(visible=False,y=900);v['observation']['scrollRegions']={'panel':{'x':0,'y':50,'w':600,'h':600}};return Response(json.dumps(v).encode())
  self.ui.opener=scroll;self.assertTrue(self.ui._prepared_navigation('compile','swipe',self.clock()+2_000_000_000));self.assertEqual(self.events[0][1]['kind'],'SCROLL_ORIGINAL_OBSERVATION');self.assertEqual(self.d.sequence,1);self.assertEqual(self.b.snapshot()['counters']['commands'],1);self.assertIn('swipe',self.spawn[0][1][0][-1]);self.assertTrue(self.spawn[0][1][0][-1].endswith('250'))
 def test_counter_cap_never_refunded_and_no_sequence_or_popen(self):
  with self.b._locked():
   state=self.b._state();state['counters']['commands']=3700;self.b._save(state)
  with self.assertRaisesRegex(ValueError,'SOURCE_COUNTER'):self.prepare()
  self.assertEqual(self.b.snapshot()['counters']['commands'],3700);self.assertEqual(self.d.sequence,0);self.assertFalse(self.spawn);self.assertFalse(self.b.snapshot()['inFlight'])
 def test_wrong_source_clock_reversal_and_device_identity_refuse(self):
  c=self.prepare();self.select(c)
  try:
   with c.retain():
    c.retained=True;self.clock.n=c.created-1
    with self.assertRaisesRegex(ValueError,'MONOTONIC'):self.dispatch(c)
    self.clock.n=c.created;old=self.d.adb;self.d.adb='/foreign'
    with self.assertRaisesRegex(ValueError,'EXACT_SINGLE_USE'):self.dispatch(c)
    self.d.adb=old
    original=self.d._check_budget_actor
    with patch.object(self.d,'_check_budget_actor',lambda:{**original(),'sourceIdentity':'foreign'}),self.assertRaisesRegex(ValueError,'SAME_SOURCE'):self.dispatch(c)
  finally:c.close()
 def test_bounded_trace_preserves_critical_path_and_first_failure(self):
  self.ui.tap('compile');d=self.d.navigation08_diagnostic;self.assertIn('HTTP',d['criticalSpans']);self.assertIn('retention',d['criticalSpans']);self.assertIn('prePopen',d['criticalSpans']);self.assertLess(d['criticalSpans']['retention'][1],d['criticalSpans']['prePopen'][0]);self.assertLessEqual(len(M.encoded(d)),10000)
  trace=N.StageTrace()
  for i in range(200):
   with trace.span('payload_file_fsync'):pass
  v=trace.snapshot();self.assertLessEqual(len(M.encoded(v)),8192);self.assertLessEqual(len(v.get('rows',[])),48);self.assertGreater(v['totalCompleted'],48)
 def test_capture_storage_secondary_preserves_popen_primary(self):
  primary=OSError('OWNED_POPEN_PRIMARY')
  with patch.object(A.subprocess,'Popen',side_effect=primary),patch.object(self.d.store,'command_bytes',side_effect=OSError('STORAGE_SECONDARY')):
   with self.assertRaises(OSError)as cm:self.ui.tap('compile')
  self.assertIs(cm.exception,primary);self.assertTrue(any('PERSISTENCE_SECONDARY'in n for n in primary.__notes__));self.assertEqual(self.d.navigation08_diagnostic['failure'],'OSError:OWNED_POPEN_PRIMARY')
 def test_command_oversized_prefix_retained_failed(self):
  class OutputChild(Child):
   def __init__(child,*args,**kwargs):
    super().__init__(*args,**kwargs);child.stdout.close();r,w=os.pipe();os.write(w,b'x'*65);os.close(w);child.stdout=os.fdopen(r,'rb',buffering=0)
  with patch.object(A.subprocess,'Popen',OutputChild),self.assertRaisesRegex(ValueError,'OVERSIZED_PREFIX'):self.ui.tap('compile')
  self.assertEqual(self.d.sequence,1);self.assertFalse(self.d.last_command['captureComplete']);self.assertEqual(self.d.last_command['stdoutRef']['bytes'],65);self.assertEqual(self.b.snapshot()['counters']['commands'],1)
class Current(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.replay=C.source_replay()
 def test_actual_raw86_full_source_registry_status_join_no_promotion(self):
  v=self.replay;self.assertEqual(len(v['table']['files']),86);self.assertEqual(v['registryProof']['activeJournals'],3);self.assertEqual(v['registryProof']['counters']['committedGenerations'],11);self.assertEqual(v['quarantine']['registryDisposition'],'OPEN');self.assertFalse(v['quarantine']['closeProven']);self.assertEqual(len(v['closedUnused']),2)
 def test_real_forensic_prior_normal_but_not_qualification(self):
  a=self.replay['asset'];m={'native':{'APK_SHA256':a['APKSHA256'],'sourceSHA256':a['nativeSourceSHA256']}}
  with patch.object(C,'source_replay',return_value=self.replay):p=C.forensic_prior(m)
  self.assertFalse(p['qualification']);self.assertEqual(p['slot'],'m1105');self.assertIn('NOT_QUALIFICATION',p['scope'])
 def test_current86_rejects_old83_even_same_apk(self):
  a=self.replay['asset'];p=R/'evidence/betarc01/m801/sessions/beta-rc01-forensic-capture01/native-restart-metadata.tar'
  with patch.object(C,'source_replay',return_value=self.replay),self.assertRaisesRegex(ValueError,'EXACT86'):C.reconcile(p,C.historical.M801_SHA,source_candidate='a'*64,native_apk_sha=a['APKSHA256'],native_source_sha=a['nativeSourceSHA256'])
 def test_selected_open_cannot_be_closed_or_archived(self):
  a=self.replay['asset']
  with self.assertRaisesRegex(ValueError,'SELECTED_ORIGINAL_CLOSE_REQUIRED'):C.verify_storage(R/a['raw']['path'],C.RAW_SHA,C.HEAD,source_candidate=a['observedCandidateSHA256'],archive_receivers=[self.replay['archiveReceiver']],approved_sources=[],node='NOT_CALLED',require_selected_closed=[C.OPEN])
 def test_asset_hostile_identity_and_open_reclassification(self):
  real=Path.read_bytes;target=B/'source/aeris_runtime/assets/current-state08-originals.json'
  for key,value in [('quarantine',{'generation':C.OPEN,'registryDisposition':'UNUSED'}),('state',{**self.replay['asset']['state'],'lifetimeGenerations':10}),('table',{**self.replay['table'],'files':{}})]:
   v=copy.deepcopy(self.replay['asset']);v[key]=value
   def changed(p):return M.encoded(v)if p==target else real(p)
   with patch.object(Path,'read_bytes',changed),self.assertRaises((ValueError,KeyError)):C.asset()
 def test_current_table_missing_extra_mode_uid_gid_mutations(self):
  original=C.historical.rich;target=R/self.replay['asset']['raw']['path']
  for mode in('missing','extra','mode','uid','gid'):
   def changed(path,digest):
    table,scan=original(path,digest)
    if Path(path)==target:
     table=copy.deepcopy(table);n=next(n for n in table['files']if 'product-input01/'in n)
     if mode=='missing':del table['files'][n]
     elif mode=='extra':table['files']['files/extra']={'mode':384,'uid':10141,'gid':10141,'bytes':0,'sha256':'0'*64}
     else:table['files'][n][mode]+=1
    return table,scan
   with patch.object(C.historical,'rich',changed),self.assertRaisesRegex(ValueError,'EXACT_FULL_TABLE'):C.source_replay()
 def test_fresh_roles_history_foreign_scope(self):
  self.assertEqual(P.sdk_slots(),('m1701','m1702'));self.assertEqual(P.slot('native-gate'),'g109');self.assertEqual(P.slot('forensic'),'m1705');self.assertEqual(len(P.plan()['roles']),18)
  from aeris_runtime.history_storage import history_roots
  self.assertEqual(len(history_roots(R/'evidence/betarc01')),35)
  for slot in('m1501','m1502','g107','m1105','m1601','m1602','g108','m1605'):
   with self.assertRaises(ValueError):P.role_for_slot(slot)
if __name__=='__main__':signal.alarm(90);unittest.main(verbosity=2)
