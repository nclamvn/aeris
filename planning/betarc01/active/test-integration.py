"""Bounded in-checkout synthetic mocks; no SDK/AP/Android actors."""
from pathlib import Path
import ast,copy,contextlib,hashlib,io,json,os,struct,subprocess,sys,tempfile,time,unittest,zlib
from types import SimpleNamespace as NS
from unittest.mock import patch
B=Path(__file__).resolve().parent;R=B.parents[2];sys.path[:0]=[str(B/'source'),str(R)];os.environ['AERIS_REPOSITORY_ROOT']=str(R);sys.dont_write_bytecode=True
from aeris_runtime import inventory as I,product_inputs,history_storage as HS,journey as J
from aeris_runtime.check_metrics import CheckMetrics
from pilot.betaintegrated01.control01.mavlink import crc,DEFINITIONS

def wire(mid,payload,system=255,component=190):
 h=bytes([0xfd,len(payload),0,0,1,system,component])+mid.to_bytes(3,'little');return h+payload+crc(h[1:]+payload,DEFINITIONS[mid][2]).to_bytes(2,'little')
def item(seq=0):return dict(seq=seq,command=16,mission_type=0,autocontinue=1,param1=0.,param2=0.,param3=0.,param4=0.,x=108540000,y=1068070000,z=10.,frame=3,current=0)
def itemwire(q,target=(42,1)):
 return wire(73,struct.pack('<ffffiifHHBBBBBB',*[q[k]for k in ('param1','param2','param3','param4','x','y','z','seq','command')],*target,q['frame'],q['current'],q['autocontinue'],0))
def oracle():
 o=J.PreparationOracle({});q=item();n=time.monotonic_ns();raw=itemwire(q);o.event('NATIVE_RX',{'rawHex':raw.hex()},{'observedHostNs':n});o.event('FORWARD_INTENT',{'direction':'toAP','rawHex':raw.hex()},{'observedHostNs':n});o.event('FORWARD_LOCAL_RETURN',{'direction':'toAP','sentBytes':len(raw)},{'observedHostNs':n});ap=itemwire(q,(255,190));ap=wire(73,bytes.fromhex(ap.hex())[10:-2],42,1);o.event('AP_RELAY_RX',{'rawHex':ap.hex()},{'observedHostNs':n});hb=wire(0,struct.pack('<IBBBBB',0,2,3,0,4,3),42,1);o.event('AP_RELAY_RX',{'rawHex':hb.hex()},{'observedHostNs':n});return o,q

class Integration(unittest.TestCase):
 def test_finite_history_pins_actual_baselines_without_execution(self):
  roots=HS.history_roots(R/'evidence/betarc01');self.assertEqual(len(roots),23);self.assertFalse(set(q.name for q in roots)&set(I.NOMINAL_SLOTS))
 def fixture(self,tmp):
  r=Path(tmp);e=r/'evidence/betarc01/g201';old=r/'evidence/betarc01/m1001';active=r/'evidence/betarc01/m1101';planning=r/'planning';avd=r/'avd'
  for p in(e,old,active,planning,avd):p.mkdir(parents=True)
  for n in('aeris_runtime','native/mission-runtime','native/betasim-integrated01','native/betasim-application09'):(r/n).mkdir(parents=True)
  for tree in(old,active):
   a=tree/'attempts/attempt-1-cases';a.mkdir(parents=True);(a/'case-1.json').write_text(json.dumps({'context':{'run':'one'}}));s=tree/'sessions/one';(s/'raw').mkdir(parents=True);(s/'simulation/AP-state').mkdir(parents=True);(s/'raw/frame').write_bytes(b'raw');(s/'native-closed.tar').write_bytes(b'export');(tree/'metadata.json').write_bytes(b'history')
  (e/'candidates').mkdir();selected=old/'sessions/one/native-closed.tar';contract=r/'contract.json';contract.write_text(json.dumps({'pins':{str(selected.relative_to(r)):'declared'}}));baseline={'format':'aeris-runtime-avd-baseline','version':1,'path':str(avd),'allocatedBytes':0,'observedHostNs':time.monotonic_ns(),'growthPolicy':'SUM_POSITIVE_PER_PATH_DEVICE_INODE_NO_CONTRACTION_OFFSET','fileAllocations':{}}
  return r,e,old,active,planning,avd,selected,contract,baseline
 def scan(self,f,native=None):
  r,e,old,active,planning,avd,selected,contract,baseline=f
  from aeris_runtime import input_roles10
  with patch.object(I,'repository',return_value=r),patch.object(product_inputs,'CONTRACT',contract),patch.object(HS,'history_roots',return_value=(old,)),patch.object(input_roles10,'inputs',return_value=[]):return I.Inventory(e,planning,avd,baseline,native=native)()
 def test_history_completed_active_current_accounted_selected_export_overlap(self):
  with tempfile.TemporaryDirectory(dir=B,prefix='integration-owned-')as t:
   f=self.fixture(t);v=self.scan(f);self.assertEqual(v['historyStorageRoots'],['m1001','m1101']);self.assertEqual(v['exportBytes'],0);self.assertEqual(v['retainedHistoryExportLogicalBytes'],12);self.assertEqual(v['explicitRawExclusionCount'],0);self.assertGreater(v['historicalMetadataBytesDisclosedNotCurrentQuota'],0);self.assertGreater(v['additionalSelectedInputMetadataBytes'],0)
   # Physical total equals independent no-alias inode stat union of owned roots
   # and selected source roots; a selected historical export is counted once.
   seen=set();physical=0
   for root in(f[1],f[2],f[3],f[4]):
    for p in(root,*root.rglob('*')):
     s=p.stat();key=(s.st_dev,s.st_ino)
     if key not in seen:seen.add(key);physical+=s.st_blocks*512
   self.assertEqual(v['allDeclaredStorageUniquePhysicalBytes'],physical);self.assertLess(v['taskAllocatedBytes'],physical)
   # Current task includes the selected old export, not all unselected history.
   expected=sum(p.stat().st_blocks*512 for root in(f[1],f[4])for p in(root,*root.rglob('*')))+f[6].stat().st_blocks*512;self.assertEqual(v['taskAllocatedBytes'],expected)
 def test_unknown_missing_alias_history_fail(self):
  with tempfile.TemporaryDirectory(dir=B,prefix='integration-owned-')as t:
   f=self.fixture(t);foreign=f[1].parent/'foreign';foreign.mkdir()
   with self.assertRaisesRegex(ValueError,'UNDECLARED'):self.scan(f)
   foreign.rmdir();f[2].rename(f[2].with_name('gone'))
   with self.assertRaisesRegex(ValueError,'HISTORY_MISSING'):self.scan(f)
 def test_history_selected_export_retains_metadata_charge(self):
  with tempfile.TemporaryDirectory(dir=B,prefix='integration-owned-')as t:
   f=self.fixture(t);v=self.scan(f);self.assertGreaterEqual(v['additionalSelectedInputMetadataBytes'],f[6].stat().st_blocks*512);self.assertEqual(v['exportBytes'],0);self.assertEqual(v['retainedHistoryExportLogicalBytes'],12)
 def test_metrics_fixed_memory_no_io_serialize_or_hash(self):
  m=CheckMetrics()
  with patch.object(Path,'read_bytes',side_effect=AssertionError('IO')),patch.object(json,'dumps',side_effect=AssertionError('JSON')),patch.object(hashlib,'sha256',side_effect=AssertionError('HASH')):
   for n in range(100):m.record(n%8,n,n+4,2)
  self.assertEqual(len(m.rows),16);self.assertEqual(m.snapshot()['totalStageObservations'],100);self.assertEqual(sum(x[0]for x in m.totals),100)
 def test_metrics_retain_primary_error_and_wall_cpu(self):
  m=CheckMetrics(clock=iter([10,30]).__next__,cpu=iter([5,8]).__next__)
  with self.assertRaisesRegex(RuntimeError,'PRIMARY'):
   with m.span('transport'):raise RuntimeError('PRIMARY')
  self.assertEqual(m.rows[0],(5,10,20,3));self.assertEqual(m.totals[5],[1,20,3,20,3])
 def test_metrics_bad_clock_types_refuse_and_no_authority(self):
  m=CheckMetrics()
  for args in((0,0,True,0),(0,3,2,1),(0,0,1,-1)):
   with self.assertRaises(ValueError):m.record(*args)
  self.assertFalse(m.snapshot()['authority'])
 def test_diagnostic_span_failure_does_not_mask_original(self):
  m=CheckMetrics()
  with patch.object(m,'record',side_effect=OSError('AUX')):
   with self.assertRaisesRegex(RuntimeError,'PRIMARY'):
    with m.span('writer'):raise RuntimeError('PRIMARY')
  self.assertEqual(m.failed,'OSError')
 def test_prefix_wire_upload_readback_disarmed_positive(self):
  o,q=oracle();p=o.finish([q],[q]);self.assertTrue(p['noArmOrModeOrManualIngress']);self.assertEqual(p['CRCVerifiedTxMissionItems'],1)
 def test_prefix_forbids_arm_mode_manual_and_bad_crc(self):
  for mid,p in((76,struct.pack('<fffffffHBBB',1,0,0,0,0,0,0,400,42,1,0)),(11,b'\0'*6),(70,b'\0'*38),(69,b'\0'*30)):
   o,q=oracle()
   with self.assertRaises(Exception):o.event('NATIVE_RX',{'rawHex':wire(mid,p).hex()},{'observedHostNs':time.monotonic_ns()})
  o,q=oracle();raw=bytearray(itemwire(q));raw[-1]^=1
  with self.assertRaises(Exception):o.event('NATIVE_RX',{'rawHex':bytes(raw).hex()},{'observedHostNs':time.monotonic_ns()})
 def test_partial_relevant_tx_refuses_benign_ap_tail_not_global_idle(self):
  o,q=oracle();raw=wire(0,struct.pack('<IBBBBB',0,2,3,0,4,3),42,1);o.event('AP_RELAY_RX',{'rawHex':raw[:4].hex()},{'observedHostNs':time.monotonic_ns()});self.assertEqual(o.finish([q],[q])['trailingAPPartialBytesNotUsedAsEvidence'],4)
  o.event('NATIVE_RX',{'rawHex':itemwire(q)[:5].hex()},{'observedHostNs':time.monotonic_ns()})
  with self.assertRaisesRegex(ValueError,'COMPLETE_DISARMED'):o.finish([q],[q])
 def test_missing_forward_readback_wrong_upload_and_stale_reject(self):
  for mode in('forward','download','upload','stale'):
   o,q=oracle()
   if mode=='forward':o.upload=[]
   if mode=='download':o.download=[]
   if mode=='upload':o.upload=[itemwire({**q,'x':q['x']+1})[10:-2].hex()]
   if mode=='stale':o.heartbeat_clock=0
   with self.assertRaises(ValueError):o.finish([q],[q])
 def test_readback_numeric_home_camera_rules(self):
  q=item();h={'lat':10.854,'lon':106.807,'amsl':10};J.compare_readback([q],[q],h)
  for v in({**q,'command':17},{**q,'x':q['x']+3},{**q,'param1':1.}):
   with self.assertRaises(ValueError):J.compare_readback([q],[v],h)
  with self.assertRaises(ValueError):J.compare_readback([q],[q],{**h,'amsl':100})
 def test_phase_with_real_capture_keeps_name_context_and_resource_phase(self):
  events=[];ctx={'run':'mock','epoch':'e','boot':'b','operator':'p','generation':'g','profileId':'s'};owner=NS(digest='a'*64,event=lambda k,d:events.append((k,d)),write=lambda n,b:{'bytes':42,'sha256':'b'*64});c={'context':ctx,'phase':'ROOT_AP_READY','uiDriver':NS(last_state_capture={'validated':True,'responseComplete':True,'raw':b'{"ok":true}', 'startedNs':1,'receivedNs':2})}
  with patch.object(J,'preparation',return_value={'flightAcceptance':False}):J.checkpoint(owner,c,J.PHASES[0])
  self.assertEqual(c['journeyName'],J.PHASES[0]);self.assertEqual(events[0][0],'JOURNEY_'+J.PHASES[0]);self.assertEqual(c['phase'],'ROOT_AP_READY');self.assertEqual(events[0][1]['context'],ctx)
  with self.assertRaisesRegex(ValueError,'PHASE_ORDER'):J.checkpoint(owner,c,J.PHASES[0])
  with self.assertRaisesRegex(ValueError,'PHASE_ORDER'):J.checkpoint(owner,c,J.PHASES[3])
 def test_incomplete_capture_or_failed_event_cannot_advance(self):
  owner=NS(digest='a'*64,event=lambda *a:(_ for _ in()).throw(OSError('UNCOMMITTED')));c={'context':{},'phase':'ROOT_AP_READY'}
  with patch.object(J,'preparation',return_value={}):
   with self.assertRaisesRegex(OSError,'UNCOMMITTED'):J.checkpoint(owner,c,J.PHASES[0])
  self.assertNotIn('journeyIndex',c)
 def test_ajz_actual_node_writer_open_prefix_and_corruption(self):
  script="""import{BrokerCapture}from'./planning/betasim-integrated01/product/broker-capture.mjs';const parts=[];const c=new BrokerCapture({write:async(n,b)=>{parts.push(b);return{};}},'flight-00000000-0000-0000-0000-000000000001');c.append('TEST',{value:1});await c.flush();console.log(Buffer.concat(parts).toString('base64'));await c.close();"""
  import base64
  r=subprocess.run(['/usr/local/bin/node','--input-type=module','-e',script],cwd=R,capture_output=True,timeout=10,check=True);self.assertFalse(r.stderr);raw=base64.b64decode(r.stdout);plain,rows,head=J.decode_open_prefixes([('mock',{},raw)]);self.assertEqual(rows[0]['kind'],'TEST')
  for bad in(raw[:-1],raw+b'x',raw[:30],raw[:-1]+bytes([raw[-1]^1])):
   with self.assertRaises(Exception):J.decode_open_prefixes([('mock',{},bad)])
 def test_real_primary_polygon_corridor_compiler_float_wire_roundtrip(self):
  r=subprocess.run(['/usr/local/bin/node',str(B/'compiler-fixture.mjs')],cwd=R,capture_output=True,timeout=15,check=True);self.assertFalse(r.stderr);self.assertLess(len(r.stdout),131072)
  for fixture in json.loads(r.stdout):
   o=J.PreparationOracle({});n=time.monotonic_ns()
   for tx,rx in zip(fixture['tx'],fixture['rx']):
    raw=bytes.fromhex(tx);o.event('NATIVE_RX',{'rawHex':tx},{'observedHostNs':n});o.event('FORWARD_INTENT',{'direction':'toAP','rawHex':tx},{'observedHostNs':n});o.event('FORWARD_LOCAL_RETURN',{'direction':'toAP','sentBytes':len(raw)},{'observedHostNs':n});o.event('AP_RELAY_RX',{'rawHex':rx},{'observedHostNs':n})
   o.event('AP_RELAY_RX',{'rawHex':wire(0,struct.pack('<IBBBBB',0,2,3,0,4,3),42,1).hex()},{'observedHostNs':n});J.compare_readback(fixture['expected'],fixture['actual'],fixture['home']);o.finish(fixture['expected'],fixture['actual'])
   # Known benign heartbeat prefix does not require globally idle transport.
   o.event('NATIVE_RX',{'rawHex':wire(0,struct.pack('<IBBBBB',0,2,3,0,4,3))[:11].hex()},{'observedHostNs':n});o.finish(fixture['expected'],fixture['actual'])
 def test_mission_type_and_foreign_target_cannot_satisfy_readback(self):
  for mode in('type','target'):
   o,q=oracle();p=bytearray(bytes.fromhex(o.download[0]));p[37]=1 if mode=='type'else 0
   if mode=='target':p[32]=4
   o.download=[p.hex()]
   with self.assertRaisesRegex(ValueError,'RAW_AP_READBACK_JOIN'):o.finish([q],[q])
 def test_diagnostic_begin_clock_and_backlog_faults_preserve_body(self):
  original=RuntimeError('EXACT_PRIMARY');m=CheckMetrics(clock=lambda:(_ for _ in()).throw(OSError('CLOCK')))
  with self.assertRaises(RuntimeError)as caught:
   with m.span('writer'):raise original
  self.assertIs(caught.exception,original);self.assertEqual(m.failed,'OSError');m.transport(1,0,2,'bad');self.assertEqual(m.failed,'ValueError')
 def preparation_fixture(self,tmp,mode=None):
  import base64,threading
  from pilot.betaintegrated01.runtime.ap_stage import canonical
  root=Path(tmp);product=root/'product';(product/'journal').mkdir(parents=True);rawroot=root/'raw/transport-journal';rawroot.mkdir(parents=True)
  context={'run':'synthetic','epoch':'epoch','boot':'boot','operator':'pilot','generation':'generation','profileId':'WORKBENCH_SIM_V1'};short={k:v for k,v in context.items()if k!='profileId'};q=item();mission='a'*64;plan='b'*64;session_context={**short,**({'epoch':'foreign'}if mode=='context'else{})}
  records=[['ROOT_WIRE_SESSION',{'context':{'context':session_context},'missionSha256':mission,'planSha256':plan}],['READBACK_VERIFIED',{'expected':[q],'actual':[q],'home':{'lat':10.854,'lon':106.807,'amsl':10},'missionSha256':mission}]]
  if mode=='sourceArm':records.append(['TX_INTENT',{'id':76,'fields':{'command':400,'param1':1}}])
  script="import fs from'node:fs';import{BrokerCapture}from'./planning/betasim-integrated01/product/broker-capture.mjs';const parts=[];const c=new BrokerCapture({write:async(n,b)=>{parts.push(b);return{};}},'flight-00000000-0000-0000-0000-000000000001');for(const[k,d]of JSON.parse(fs.readFileSync(0,'utf8')))c.append(k,d);await c.flush();console.log(Buffer.concat(parts).toString('base64'));await c.close();"
  r=subprocess.run(['/usr/local/bin/node','--input-type=module','-e',script],input=json.dumps(records).encode(),capture_output=True,cwd=R,timeout=10,check=True);part=base64.b64decode(r.stdout);name='journal/flight-00000000-0000-0000-0000-000000000001-s01.ajz01';(product/name).write_bytes(part)
  walbody={'seq':1,'previousHash':'0'*64,'kind':'PRODUCT_MISSION_BOUND','data':{'model':{'binding':{'missionSha256':mission,'planSha256':plan}}}};wal=canonical({**walbody,'hash':hashlib.sha256(canonical(walbody)).hexdigest()})+b'\n';(product/'journal/workspace.jsonl').write_bytes(wal)
  writer=NS(root=product,lock=threading.Lock(),committed_files={name:{'bytes':len(part),'writeSequence':1},'journal/workspace.jsonl':{'bytes':len(wal),'writeSequence':2}},committed_prefix=lambda n:(wal,{'bytes':len(wal),'writeSequence':2}))
  events=[];n=time.monotonic_ns()
  def receive(direction,raw):
   events.extend([('NATIVE_RX'if direction=='toAP'else'AP_RELAY_RX',{'rawHex':raw.hex(),'hostNs':n}),('FORWARD_INTENT',{'direction':direction,'rawHex':raw.hex()}),('FORWARD_LOCAL_RETURN',{'direction':direction,'sentBytes':len(raw)})])
  receive('toAP',itemwire(q));ap=itemwire(q,(255,190));receive('toNative',wire(73,ap[10:-2],42,1));receive('toNative',wire(0,struct.pack('<IBBBBB',0,2,3,0,4,3),42,1))
  if mode=='wireArm':receive('toAP',wire(76,struct.pack('<fffffffHBBB',1,0,0,0,0,0,0,400,42,1,0)))
  previous='0'*64;lines=[]
  for seq,(kind,data)in enumerate(events):
   body={'v':2,'run':context['run'],'epoch':context['epoch'],'segment':0,'seq':seq,'previous':previous,'kind':'EVENT','frame':0,'payload':{'eventKind':kind,'data':{**data,'_boot':context['boot'],'_observedHostNs':n}}};encoded=canonical(body);previous=hashlib.sha256(bytes.fromhex(previous)+encoded).hexdigest();lines.append(canonical({'body':body,'sha256':previous,'crc32':format(zlib.crc32(encoded),'08x')})+b'\n')
  (rawroot/'segment-000000.jsonl').write_bytes(b''.join(lines));projection={'run':context['run'],'epoch':context['epoch'],'boot':context['boot'],'rawPrefixMeaning':'APPEND_EVENT_RETURNED_AFTER_ORIGINAL_FSYNC','rawJournalCommittedSequence':len(lines)-1,'rawJournalCommittedHead':previous};(root/'raw/transport-state.json').write_bytes(canonical(projection))
  if mode=='torn':(rawroot/'segment-000000.jsonl').write_bytes(b''.join(lines)[:-1])
  return NS(digest='c'*64),{'root':root,'context':context,'writer':writer}
 def test_actual_byte_prefix_preparation_full_cold_join_and_refusals(self):
  for mode in(None,'context','sourceArm','wireArm','torn'):
   with tempfile.TemporaryDirectory(dir=B,prefix='integration-owned-')as tmp:
    owner,c=self.preparation_fixture(tmp,mode)
    if mode is None:
     proof=J.preparation(owner,c);self.assertEqual(proof['context'],c['context']);self.assertTrue(proof['proof']['noArmOrModeOrManualIngress']);self.assertEqual(proof['transportCommittedPrefix']['sequence'],8);self.assertEqual(proof['workspacePrefix']['writeSequence'],2);self.assertFalse(proof['flightAcceptance'])
    else:
     with self.assertRaises(Exception):J.preparation(owner,c)
 def test_prefix_observation_waits_healthy_commit_but_not_unknown(self):
  import threading
  with tempfile.TemporaryDirectory(dir=B,prefix='integration-owned-')as t:
   owner,c=self.preparation_fixture(t);w=c['writer'];w.lock.acquire();w.inflight={'pending':True}
   def finish():
    time.sleep(.08);w.inflight=None;w.lock.release()
   job=threading.Thread(target=finish);job.start();parts,workspace=J.flight_prefixes(w);job.join();self.assertEqual(len(parts),1)
   w.failure=TimeoutError('LATE_COMMIT')
   with self.assertRaisesRegex(TimeoutError,'LATE_COMMIT'):J.flight_prefixes(w)
   w.failure=None;w.inflight={'unknown':True}
   with self.assertRaisesRegex(J.SourceIntegrityError,'UNKNOWN_COMMIT'):J.flight_prefixes(w)
 def test_actual_companion_alias_selects_single_active_entry(self):
  from aeris_runtime import node_alias_h9 as n
  owner=NS(candidate=R/'candidate-synthetic',digest='a'*64,root=R/'evidence/betarc01/g201',budget=NS(snapshot=lambda:{'counters':{'cases':1}}),manifest={'productInputClosure':{}});graph={'aliases':{n.LEGACY:n.LOADER,n.LEGACY_ENTRY:n.ENTRY},'pins':{q:hashlib.sha256((R/q).read_bytes()).hexdigest()for q in(n.ENTRY,n.LOADER)}}
  argv=['/usr/local/bin/node','--import',str(R/n.LEGACY),str(R/n.LEGACY_ENTRY),'--manifest',str(owner.candidate/'candidate.json'),'--candidate-sha',owner.digest,'--descriptor',str(owner.root/'reports/product-descriptor-01.json'),'--owner-pid',str(os.getpid()),'--maximum-seconds','540']
  with patch.object(n,'validate',return_value=graph),patch.dict(os.environ,{'NODE_OPTIONS':'','NODE_PATH':''}):out=n.companion_argv(owner,argv)
  self.assertEqual(out[3],str(B/'companion.mjs'));self.assertEqual(out[2],str(R/n.LOADER));self.assertEqual(argv[3],str(R/n.LEGACY_ENTRY))
 def test_cut_freshness_is_original_not_cold_replay_completion(self):
  o,q=oracle();cut=o.heartbeat_clock+100
  with patch.object(J.time,'monotonic_ns',return_value=cut+9_000_000_000):self.assertTrue(o.finish([q],[q],cut_ns=cut)['APDisarmedObserved'])
  with self.assertRaisesRegex(ValueError,'FRESH_CRC'):o.finish([q],[q],cut_ns=cut+2_000_000_000)
 def test_new_diagnostic_unknown_never_masks_original_integrity_or_writer(self):
  events=[];owner=NS(digest='a'*64,event=lambda k,d:events.append(d));case={'context':{},'phase':'ROOT_AP_READY'}
  with patch.object(J,'preparation',side_effect=J.DiagnosticPrefixError('UNSUPPORTED_PREFIX')):J.checkpoint(owner,case,J.PHASES[0])
  self.assertEqual(events[-1]['proofStatus'],'UNKNOWN_NOT_CHECKED_NO_ACCEPTANCE');self.assertFalse(events[-1]['proof']['noArmProven']);self.assertFalse(events[-1]['flightAcceptance'])
  for original in(J.SourceIntegrityError('ORIGINAL_CRC_CONTEXT'),OSError('ORIGINAL_IO'),TimeoutError('ORIGINAL_WRITER')):
   c={'context':{},'phase':'ROOT_AP_READY'}
   with patch.object(J,'preparation',side_effect=original),self.assertRaises(type(original))as caught:J.checkpoint(owner,c,J.PHASES[0])
   self.assertIs(caught.exception,original);self.assertNotIn('journeyIndex',c)
 def test_optional_large_ui_diagnostic_does_not_change_flight_guards(self):
  events=[];owner=NS(digest='a'*64,event=lambda k,d:events.append(d));c={'context':{},'phase':'ROOT_AP_READY','uiDriver':NS(last_state_capture={'validated':True,'responseComplete':True,'raw':os.urandom(20000),'startedNs':1,'receivedNs':2})}
  with patch.object(J,'preparation',return_value={}):J.checkpoint(owner,c,J.PHASES[0])
  self.assertEqual(events[0]['proof']['originalUIStateRetention']['status'],'NOT_RETAINED_DIAGNOSTIC_ONLY');self.assertFalse(events[0]['proof']['originalUIStateRetention']['fullOriginalBytesRetained']);self.assertEqual(c['journeyName'],J.PHASES[0])
 def test_large_projection_diagnostic_falls_back_to_bounded_refs(self):
  events=[];owner=NS(digest='a'*64,event=lambda k,d:events.append(d));c={'context':{},'phase':'ROOT_AP_READY'};proof={'transportProjectionOriginal':{'padding':'x'*64000},'capturedRootHostNs':123,'transportProjectionSHA256':'b'*64,'transportCommittedPrefix':{'sequence':7,'sha256':'c'*64}}
  with patch.object(J,'preparation',return_value=proof):J.checkpoint(owner,c,J.PHASES[0])
  body=events[0];self.assertLess(len(json.dumps(body)),8192);self.assertEqual(body['proofStatus'],'UNKNOWN_NOT_CHECKED_NO_ACCEPTANCE');self.assertEqual(body['proof']['capturedOriginalSummary']['capturedRootHostNs'],123);self.assertFalse(body['proof']['fullOriginalBytesRetained'])
 def test_payload_lease_before_fault_is_nonvacuous_current_and_committed_revision(self):
  import importlib.util
  spec=importlib.util.spec_from_file_location('active_scenario_test',B/'scenario.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
  lease={'payloadId':'camera','flightRun':'run','flightBoot':'boot','modelSha256':'model','planSha256':'plan','clientId':'client','clientEpoch':1,'clientInstance':'android','untilHostMonoMs':2000};state={'payloadCamera':{'deviceId':'camera','revision':2},'client':{'id':'client','epoch':1,'instance':'android','active':True},'flight':{'run':'run','request':{'boot':'boot'}},'binding':{'modelSha256':'model','planSha256':'plan'},'payloadAuthority':{'snapshot':{'observedAtHostMonoMs':1000,'leaseCount':1,'leases':[lease]}}};self.assertTrue(m.payload_lease_ready(state,1));self.assertFalse(m.payload_lease_ready(state,2))
  for key,val in(('payloadId','foreign'),('flightBoot','old'),('clientEpoch',2),('untilHostMonoMs',900)):
   bad=copy.deepcopy(state);bad['payloadAuthority']['snapshot']['leases'][0][key]=val;self.assertFalse(m.payload_lease_ready(bad,1))
  bad=copy.deepcopy(state);bad['payloadAuthority']['snapshot']['leaseCount']=0;self.assertFalse(m.payload_lease_ready(bad,1));self.assertFalse(m.payload_lease_ready({},0))
 def test_actual_scenario_prefix_reaches_global_checkpoint_before_media(self):
  import importlib.util
  spec=importlib.util.spec_from_file_location('active_scenario_prefix',B/'scenario.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);actions=[]
  class PrefixDone(Exception):pass
  class UI:
   def __init__(self,*a):pass
   def bind_geometry(self):pass
   def observation(self):pass
   def tap(self,n):actions.append(n)
   def checked(self,n):pass
   def wait_ui(self,*a,**k):return{}
   def wait(self,*a,**k):return{}
   def save_workspace(self):return{}
  def reached(o,c,n,*a):actions.append(n);raise PrefixDone()
  owner=NS(manifest={'native':{'package':'mock'}});case={'device':NS(APPLICATION_PACKAGE='mock'),'plannedSeconds':180}
  with patch.object(m,'PublicUIDriver',UI),patch.object(m,'checkpoint',reached),self.assertRaises(PrefixDone):m.run(owner,case,lambda:None)
  self.assertEqual(actions[-1],'DISARMED_MISSION_PREPARATION');self.assertIn('b-upload',actions);self.assertNotIn('video-start',actions)
 def test_product_native_inventory_does_not_shadow_history_roots(self):
  latest={'format':'aeris-betasim-native-status','state':{},'inventory':{'scope':'PRIVATE_FILES_ONLY_NOT_WHOLE_APP_DATA_DIR','allocatedBytes':1000,'logicalBytes':500,'checkpointArchiveBytes':0,'checkpointArchiveCount':0}}
  for retained in(None,{'format':'aeris-retained-old-application-private-inventory','package':'vn.rtr.aeris.mission','allocatedBytes':100,'plaintextFileLengthBytes':70}):
   with tempfile.TemporaryDirectory(dir=B,prefix='integration-owned-')as t:
    v=self.scan(self.fixture(t),NS(latest=latest,retained_inventory=retained));self.assertEqual(v['historyStorageRoots'],['m1001','m1101']);self.assertEqual(v['nativePhysicalBytes'],1000+32768+(0 if retained is None else 100));self.assertEqual(v['nativeLogicalBytes'],500+16384+(0 if retained is None else 70))
 def test_restored_observation_module_real_main_inspects_without_actors(self):
  from aeris_runtime import reboot_rc01 as O,candidate,entry,preview10,product_runtime,release_plan_h13 as P
  manifest={'sourceSHA256':{'aeris_runtime/reboot_rc01.py':hashlib.sha256(Path(O.__file__).read_bytes()).hexdigest()},'productInputClosure':{}};forecast={'metadataAdmitted':True,'artifactAdmitted':True,'diskAdmitted':True}
  for name in('ap-observation','ap-observation-repair'):
   role=P.role(name);self.assertEqual(role['newGenerations'],0);self.assertEqual(role['seconds'],180);self.assertEqual(role['driver'],'observe')
   argv=['--candidate',str(B),'--candidate-sha','a'*64,'--spec','mock-spec','--image','mock-image','--run',role['run'],'--campaign-slot',role['slot'],'--old-fault','mock-prior','--old-fault-sha','b'*64]
   with patch.object(candidate,'load',return_value=manifest),patch.object(entry,'module_origin_receipt'),patch.object(product_inputs,'validate',return_value={}),patch.object(preview10,'preview',return_value=forecast),patch.object(product_runtime,'WorkbenchRuntime',side_effect=AssertionError('NO_ACTOR')),patch.object(O,'old_fault',side_effect=RuntimeError('OLD_FAULT_BOUNDARY')),contextlib.redirect_stdout(io.StringIO()),patch.dict(os.environ,{'AERIS_H13_EXECUTION_AUTH':'','AERIS_H13_EXECUTION_SHA':''}):
    with self.assertRaises(SystemExit)as done:O.main(argv+['--inspect'])
    self.assertEqual(done.exception.code,0)
    with self.assertRaisesRegex(ValueError,'NOT_AUTHORIZED'):O.main(argv)
    with patch.object(P,'require_execution',return_value={}):
     with self.assertRaisesRegex(RuntimeError,'OLD_FAULT_BOUNDARY'):O.main(argv)
   with patch.object(candidate,'load',side_effect=AssertionError('NO_CANDIDATE_OR_ACTOR')):
    wrong=list(argv);wrong[wrong.index('--run')+1]='beta-rc01-foreign'
    with self.assertRaisesRegex(ValueError,'EXACT_PLAN_ROLE'):O.main(wrong+['--inspect'])
 def test_original_probe_cannot_use_native_or_control_ingress_and_gate_graph_reachable(self):
  from aeris_runtime import reboot_rc01 as O,release_plan_h13 as P,acceptance_rc01 as A
  self.assertEqual(set(A.CASE_GATES),set(P.kinds().values()));self.assertEqual(P.role_for_slot('r301')[0],'ap-observation');self.assertEqual(P.role_for_slot('r302')[0],'ap-observation-repair')
  base={'native_connection_seen':False,'native_bytes_seen':False,'pending_forward_seen':False,'forward_unknown':False,'forward_intent':None,'forward_pending':{'toAP':b'','toNative':b''},'seq':4,'head':'a'*64,'witness':NS(prefix={'sequence':4,'sha256':'a'*64})};self.assertEqual(O.no_native_ingress(NS(**base))['sequence'],4)
  for key in('native_connection_seen','native_bytes_seen','pending_forward_seen','forward_unknown'):
   with self.assertRaises(ValueError):O.no_native_ingress(NS(**{**base,key:True}))
  for slot in('r301','r302'):
   case={'readOnlyBootProbeRC01':True,'companion':None,'writer':NS(server=None,thread=None,inflight=None),'native':NS(latest={'forbidden':'STATUS_ACTIVITY'}),'device':NS(observer=NS(process=None))};owner=NS(root=Path(slot),case=case,check_deadline=lambda:None)
   with self.assertRaisesRegex(ValueError,'READONLY_NO_ACTOR'):O.check_probe(owner)
 def test_guard_critical_sources_exact_and_scenario_composition(self):
  old=R/'planning/betarc01/runtime-h13/source/aeris_runtime'
  for n in('host_health.py','ipc_trace10.py','backend.py','policy.py','product_writer.py'):
   self.assertEqual((B/'source/aeris_runtime'/n).read_bytes(),(old/n).read_bytes())
  s=(B/'scenario.py').read_text();self.assertLess(s.index("checkpoint(owner,case,'DISARMED"),s.index("ui.tap('video-start')"));self.assertLess(s.index("description='AIRBORNE_AUTO'"),s.index("ui.tap('b-payload-grant')"));self.assertEqual(s.count("ui.tap('b-arm')"),1)
if __name__=='__main__':unittest.main(verbosity=2)
