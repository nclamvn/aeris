"""Real Python PIDs/OS pipes/ps/ledger/pack, explicit mock actor boundary."""
import base64,hashlib,json,os,socket,subprocess,sys,time,traceback,threading
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from sealed_selection import AREA,REPO,selection
SOURCE='1'*64

def setup(stack,root,patched):
 stack.enter_context(selection(patched=patched))
 from aeris_runtime import metadata_budget as mb,metadata_campaign as mc
 stack.enter_context(patch.object(mb.MetadataBudget,'source_identity',lambda self:SOURCE))
 stack.enter_context(patch.object(mc,'metadata_root',lambda:root.parent/'release'))
 return mb

def wire(sock):return sock.makefile('rwb',buffering=0)
def send(f,v):f.write(json.dumps(v).encode()+b'\n')
def receive(f):
 raw=f.readline(65537)
 if not raw:raise RuntimeError('MOCK_CONTROL_CHILD_EOF')
 value=json.loads(raw)
 if 'error'in value:raise RuntimeError(value['error'])
 return value

def child(root,fd,patched,mode):
 f=wire(socket.socket(fileno=fd))
 with ExitStack()as stack:
  mb=setup(stack,root,patched)
  if mode!='early-claim':receive(f) # Explicit synchronization in ordinary cases.
  budget=mb.MetadataBudget.attach(root/'metadata-budget',allow_mock=True)
  if mode=='early-claim':send(f,{'beforeClaim':True})
  claim_started=time.monotonic_ns()
  if patched:
   try:budget.claim_guardian_pack()
   except ValueError as e:
    if mode!='foreign-companion':raise
    send(f,{'refused':str(e),'pid':os.getpid()});return
  claim_wait=time.monotonic_ns()-claim_started
  if mode=='duplicate-instance':
   other=mb.MetadataBudget.attach(root/'metadata-budget',allow_mock=True)
   try:other.claim_guardian_pack()
   except ValueError as e:send(f,{'refused':str(e),'pid':os.getpid()})
   else:raise AssertionError('DUPLICATE_WRITER_ACCEPTED')
   return
  guardian=root/'guardian';guardian.mkdir(mode=0o700)
  sock=socket.socket(socket.AF_UNIX);sock.bind(str(guardian/'health.sock'));os.chmod(guardian/'health.sock',0o600)
  from aeris_runtime.host_health import source_sha,budget_binding
  start=subprocess.check_output(['ps','-p',str(os.getpid()),'-o','lstart=']).decode().strip()
  binding={'version':1,'instance':'a'*32,'pid':os.getpid(),'processStart':start,'guardianSourceSHA256':SOURCE,'healthSourceSHA256':source_sha(),**budget_binding(budget)}
  launch={'guardianPID':os.getpid(),'guardianProcessStart':start,'healthBinding':binding}
  budget.write_member_value('launch.json',launch)
  budget.write('guardian',guardian/'query-output.raw',b'guardian original\n',append=True)
  print('guardian stdout original',flush=True);print('guardian stderr original',file=sys.stderr,flush=True)
  send(f,{'pid':os.getpid(),'launch':budget.member_reference('launch.json'),'claimWaitNs':claim_wait})
  writer=None
  if mode=='concurrent':
   def write_more():
    for i in range(8):
     budget.write('guardian',guardian/'query-output.raw',('concurrent-%02d\n'%i).encode(),append=True);time.sleep(.002)
   writer=threading.Thread(target=write_more);writer.start()
  command=receive(f)
  if writer is not None:writer.join(timeout=3);assert not writer.is_alive()
  if command['action']=='normal':
   budget.seal_member('query-output.raw')
   send(f,{'closed':True});sock.close();return
  if command['action']=='failure':
   budget.begin_failure_drain(RuntimeError('MOCK_EXPECTED_CHILD_FAILURE'))
   budget.write_member_value('closure.json',{'mockOnly':True,'failure':'MOCK_EXPECTED_CHILD_FAILURE','normalCompletedClosureClaimed':False},closing=True)
   print('guardian failed tail',flush=True);send(f,{'failed':True});sock.close();raise SystemExit(7)
  if command['action']=='exit':sock.close();return
  raise ValueError('UNKNOWN_MOCK_COMMAND')

def scenario(mode):
 fixed=mode!='baseline'
 with TemporaryDirectory(prefix='.ew03-',dir=REPO)as temp,ExitStack()as stack:
  home=Path(temp);root=home/'m5501';root.mkdir()
  mb=setup(stack,root,fixed);budget=mb.MetadataBudget(root/'metadata-budget',inventory=lambda:{'metadataBytes':0},mock=True)
  assert budget.admit()['admitted']
  def retain():
   destination=AREA/'mock-evidence'/mode;destination.mkdir(parents=True,exist_ok=True)
   files=[root/'guardian/normal-evidence.pack',budget.state_path]+list(root.glob('sessions/root-guardian/host-queries/identity-*.json'))
   files+=list(root.glob('observer/diagnostic-*/close.json'))
   files+=list(root.glob('diagnostics/guardian-process/*'))
   files+=list(root.glob('observer/diagnostic-*/*.raw'))
   rows=[]
   for path in files:
    if not path.is_file()or path.is_symlink():continue
    raw=path.read_bytes();relative=path.relative_to(root);target=destination/relative;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
    rows.append({'path':str(relative),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
   (destination/'manifest.json').write_text(json.dumps({'mockOnly':True,'sourceIdentityIsFixture':True,'files':rows},indent=2)+'\n')
  stack.callback(retain)
  from aeris_runtime.product_runtime import WorkbenchRuntime
  owner=WorkbenchRuntime.__new__(WorkbenchRuntime);owner.budget=budget;owner.root=root;owner.digest=budget.snapshot()['releaseEscrow']['release']
  tail=budget.prepare_diagnostic_tail(owner)
  from aeris_runtime.diagnostic_job import DiagnosticJob
  from aeris_runtime.host_health import GuardianClient
  from aeris_runtime.member_pack import read_reference
  import aeris_runtime.member_pack as mp
  stack.enter_context(patch.object(mp,'selected_logical_path',lambda path:Path(path).parent==root/'guardian'and Path(path).name in mp.MEMBERS))
  # Profile fixture maps a temporary mock case, never a production slot.
  if not fixed:
   import aeris_runtime.storage_profile as sp
   original=sp.selected_profile
   stack.enter_context(patch.object(sp,'selected_profile',lambda path,**kw:original(path,mock_budget=budget)))
  if mode=='underfunded':
   with budget._locked():
    v=budget._state();v['remaining']['command_receipts']=16383;budget._save(v)
   calls=[]
   job=DiagnosticJob(budget,root/'diagnostics/guardian-process',spawn=lambda *a,**k:calls.append(1))
   try:job.start([sys.executable,'-c','pass'])
   except ValueError as e:assert str(e)=='METADATA_PRE_DISPATCH_RESERVATION:command_receipts'
   else:raise AssertionError('UNDERFUNDED_SPAWN_ACCEPTED')
   assert not calls
   return {'case':mode,'pass':True,'spawned':False}
  if mode=='capture-init-failed':
   import aeris_runtime.diagnostic_job as dj
   def actual_spawn(argv,**kw):return subprocess.Popen(argv,**kw)
   job=DiagnosticJob(budget,root/'diagnostics/guardian-process',spawn=actual_spawn)
   with patch.object(dj,'OwnedOutput',side_effect=RuntimeError('MOCK_CAPTURE_INIT_FAILURE')):
    try:job.start([sys.executable,'-c','print(123)'])
    except RuntimeError as e:assert str(e)=='MOCK_CAPTURE_INIT_FAILURE'
    else:raise AssertionError('EXPECTED_CAPTURE_INIT_FAILURE')
   result=job.wait(time.monotonic_ns()+5_000_000_000)
   assert result['capture']['captureComplete']is False and result['normalCloseQualified']is False and job.lease in budget.snapshot()['inFlight']
   return {'case':mode,'pass':True,'rootPID':os.getpid(),'guardianPID':job.process.pid,'captureComplete':False,'receiptDurable':True,'leaseHeld':True}
  parent,remote=socket.socketpair();parent.settimeout(10);control=wire(parent);stack.callback(parent.close);stack.callback(remote.close)
  def spawn(argv,**kw):return subprocess.Popen(argv,pass_fds=(remote.fileno(),),**kw)
  job=DiagnosticJob(budget,root/'diagnostics'/('product-other'if mode=='foreign-companion'else'guardian-process'),spawn=spawn)
  if mode=='early-claim':
   bind=budget.bind_lease_child
   def delayed_bind(token,pid):
    assert receive(control)['beforeClaim'];time.sleep(.15);return bind(token,pid)
   stack.enter_context(patch.object(budget,'bind_lease_child',delayed_bind))
  argv=[sys.executable,str(Path(__file__).resolve()),'--child',str(root),str(remote.fileno()),str(int(fixed)),mode]
  pid=job.start(argv)
  def reap():
   if job.process.poll()is None:job.process.terminate()
   try:job.process.wait(timeout=5)
   except subprocess.TimeoutExpired:job.process.kill();job.process.wait(timeout=5)
   if job.output is not None:job.output.thread.join(timeout=3)
  stack.callback(reap);remote.close()
  if mode!='early-claim':send(control,{'enrolled':pid})
  ready=receive(control)
  if mode=='early-claim':assert ready['claimWaitNs']>100_000_000
  if mode in('duplicate-instance','foreign-companion'):
   assert ready['refused']==('MEMBER_ENROLLED_GUARDIAN_CHILD_ONLY'if mode=='foreign-companion'else'MEMBER_NO_REATTACH_OR_UNCERTAIN_REUSE')
   result=job.wait(time.monotonic_ns()+5_000_000_000);assert result['exit']==0
   return {'case':mode,'pass':True,'rootPID':os.getpid(),'guardianPID':pid,'refused':ready['refused']}
  pack=root/'guardian/normal-evidence.pack';before=pack.read_bytes();state=budget.snapshot();initial_query_remaining=state['remaining']['host_queries']
  assert read_reference(pack,ready['launch'],require_sealed=True)
  failure=mode in('baseline','failed-close','root-logical','root-physical','query-failed','unknown-io','producer-killed')
  if mode=='query-failed':
   send(control,{'action':'exit'});job.process.wait(timeout=5)
  if mode in('baseline','query-failed'):
   try:GuardianClient(root/'guardian',SOURCE,budget=budget,allow_mock=True)
   except (ValueError,RuntimeError)as e:
    reason=str(e)
    if mode=='baseline':assert reason=='MEMBER_NO_REATTACH_OR_UNCERTAIN_REUSE',reason
    else:assert reason.startswith('BOUNDED_COMMAND_EXIT:'),reason
   else:raise AssertionError('EXPECTED_ROOT_INIT_FAILURE')
  else:
   client=GuardianClient(root/'guardian',SOURCE,budget=budget,allow_mock=True)
   assert client.binding['pid']==pid
   assert pack.read_bytes().startswith(before)if mode=='concurrent'else pack.read_bytes()==before
   evidence=json.loads((root/'sessions/root-guardian/host-queries/identity-01.json').read_bytes())
   original=base64.b64decode(evidence['stdoutBase64']);assert original.decode().strip()==client.binding['processStart']
   assert hashlib.sha256(original).hexdigest()==evidence['stdoutSHA256']and evidence['authority']is False
   assert budget.snapshot()['remaining']['host_queries']<initial_query_remaining
   assert budget._member_encoder is None
   if mode=='two-clients':
    second=GuardianClient(root/'guardian',SOURCE,budget=budget,allow_mock=True);assert second.binding==client.binding
    assert (root/'sessions/root-guardian/host-queries/identity-02.json').exists()and pack.read_bytes()==before
    try:GuardianClient(root/'guardian',SOURCE,budget=budget,allow_mock=True)
    except ValueError as e:assert str(e)=='ROOT_IDENTITY_SOURCE2_CLIENT_BOUND'
    else:raise AssertionError('EXCESS_ROOT_QUERY_ACCEPTED')
   if mode in('root-logical','root-physical'):
    path=root/'guardian'/('query-output.raw'if mode=='root-logical'else'normal-evidence.pack')
    try:budget.write('guardian',path,b'foreign root\n',append=True)
    except ValueError as e:assert str(e)=='MEMBER_SINGLE_GUARDIAN_WRITER_REQUIRED'
    else:raise AssertionError('ROOT_WRITE_ACCEPTED')
    assert pack.read_bytes()==before
  if mode=='producer-killed':
   job.process.kill();job.process.wait(timeout=5)
  if mode in('failed-close','unknown-io'):
   with budget._locked():
    v=budget._state();v['closingOwners']['command_receipts']=0;budget._save(v)
   budget.begin_failure_drain(RuntimeError('MOCK_ROOT_FAILURE'))
  if mode not in('duplicate-instance','query-failed','producer-killed'):
   send(control,{'action':'failure'if failure else'normal'});closed=receive(control)
  if mode=='unknown-io':
   real=budget.write
   def fail_receipt(owner,path,raw,**kw):
    if owner=='command_receipts':raise OSError('MOCK_RECEIPT_IO_UNKNOWN')
    return real(owner,path,raw,**kw)
   with patch.object(budget,'write',fail_receipt):
    try:job.wait(time.monotonic_ns()+5_000_000_000)
    except OSError as e:assert str(e)=='MOCK_RECEIPT_IO_UNKNOWN'
    else:raise AssertionError('UNKNOWN_IO_ACCEPTED')
   cap=budget._failure_producers[id(job.close_receipt)];assert cap['uncertain']
   assert job.lease in budget.snapshot()['inFlight']
   try:job.wait(time.monotonic_ns()+5_000_000_000)
   except OSError:pass
   else:raise AssertionError('UNKNOWN_IO_RETRIED')
   return {'case':mode,'pass':True,'rootPID':os.getpid(),'guardianPID':pid,'leaseHeld':True,'unknownIOSticky':True}
  result=job.wait(time.monotonic_ns()+5_000_000_000)
  if mode=='baseline':
   assert budget.snapshot()['phase']=='FAILURE_DRAIN'
   return {'case':mode,'pass':True,'rootPID':os.getpid(),'guardianPID':pid,'reproduced':reason}
  final=budget.snapshot()
  if failure:
   assert result['normalCloseQualified']is False and result['leaseReleased']is False
   assert job.lease in final['inFlight']and result['exit']in(0,7,-9)
   ref=result['failureReceiptRef'];data=(root/ref['path']).read_bytes();assert len(data)==ref['bytes']and hashlib.sha256(data).hexdigest()==ref['sha256']
   if mode=='failed-close':assert final['closingOwners']['command_receipts']==0
   current=budget.state_path.read_bytes();assert job.wait(time.monotonic_ns()+1_000_000_000)==result and budget.state_path.read_bytes()==current
  else:
   assert result['exit']==0 and final['phase']=='LIVE'and set(final['inFlight'])=={tail}
   ref=budget.member_reference('query-output.raw');assert read_reference(pack,ref,require_sealed=True)==b'guardian original\n'+(b''.join(('concurrent-%02d\n'%i).encode()for i in range(8))if mode=='concurrent'else b'')
  return {'case':mode,'pass':True,'rootPID':os.getpid(),'guardianPID':pid,'phase':final['phase'],'packBytes':pack.stat().st_size,'usedUpperBound':final['usedUpperBound'],'receiptExit':result['exit'],'leaseHeld':failure,'captureComplete':result['capture'].get('captureComplete',all(row.get('captureComplete')for row in result['capture'].values()))}

if __name__=='__main__':
 try:
  if len(sys.argv)>1 and sys.argv[1]=='--child':
   try:child(Path(sys.argv[2]),int(sys.argv[3]),bool(int(sys.argv[4])),sys.argv[5])
   except Exception as e:
    try:send(wire(socket.socket(fileno=int(sys.argv[3]))),{'error':traceback.format_exc()})
    except BaseException:traceback.print_exc()
    raise
  else:print(json.dumps(scenario(sys.argv[1]),sort_keys=True))
 except Exception:traceback.print_exc();sys.exit(1)
