"""Real OS processes, budget locks/fsync and codec; no Android or flight actor."""
import hashlib,json,os,subprocess,sys,time,threading
from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import ExitStack
from unittest.mock import patch
from sealed_selection import AREA,REPO,selection

# Each worker is an enrolled Guardian child of the Python harness Root.
def worker(case,root):
 with ExitStack()as stack:
  stack.enter_context(selection())
  from aeris_runtime import metadata_budget as mb,metadata_campaign as mc
  stack.enter_context(patch.object(mb.MetadataBudget,'source_identity',lambda self:'1'*64))
  stack.enter_context(patch.object(mc,'metadata_root',lambda:root.parent/'release'))
  budget=mb.MetadataBudget.attach(root/'metadata-budget',allow_mock=True);budget.claim_guardian_pack()
  from aeris_runtime.member_pack import read_reference
  from aeris_runtime.emulator import SDKConsoleOutput as OwnedOutput
  from aeris_runtime.host_health import AuditQueue,HEADER
  (root/'guardian').mkdir(mode=0o700)
  budget.write_member_value('launch.json',{'mockOnly':True})
  before=budget.snapshot();start=time.monotonic_ns()
  def conserved(v):return v['usedUpperBound']+v['closureRemaining']+sum(v['remaining'].values())+sum(v['normalReserve'].values())+sum(v['normalCleanupReserve'].values())+sum(sum(x.values())for x in v['inFlight'].values())
  if case.startswith('console'):
   size=500*1024 if case!='console-normal'else 48000
   # Deterministic opaque data, actual child writes the exact pipe bytes.
   payload=b''.join(hashlib.sha256(('console-%d'%n).encode()).digest()for n in range((size+31)//32))[:size]
   path=root/'pipe-input';path.write_bytes(payload)
   lease=budget.reserve_lease({'child_output':500*1024+16384})
   process=subprocess.Popen([sys.executable,'-c',"import pathlib,sys;sys.stdin.buffer.read(1);sys.stdout.buffer.write(pathlib.Path(sys.argv[1]).read_bytes())",str(path)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
   budget.bind_lease_child(lease,process.pid)
   # Enrolment is pre-failure. For deliberate failure wait until OwnedOutput exists.
   output=OwnedOutput(budget,'guardian',process,{'stdout':root/'guardian/console.txt'},maximum_each=500*1024,lease=lease)
   if case=='console-underfunded':
    # Pre-funded source balance is exhausted before the next write; no alternate owner.
    with budget._locked():
     value=budget._state();old=value['inFlight'][lease]['child_output'];value['inFlight'][lease]['child_output']=0;value['usedUpperBound']+=old;budget._save(value)
   if case=='console-failure':budget.begin_failure_drain(RuntimeError('MOCK_EXPECTED_FAILURE'))
   process.stdin.write(b'1');process.stdin.close()
   process.wait(timeout=10)
   failed=case!='console-normal'
   try:result=output.close_failed()if failed else output.close()
   except Exception as e:
    if case!='console-underfunded':raise
    result={'failure':type(e).__name__+':'+str(e)}
   if case!='console-underfunded':
    ref=budget.member_reference('console.txt');actual=read_reference(root/'guardian/normal-evidence.pack',ref,require_sealed=not failed)
    assert actual==payload and hashlib.sha256(actual).hexdigest()==hashlib.sha256(payload).hexdigest()
    assert result['stdout']['captureComplete']is True,result
   after=budget.snapshot();debits=after['memberFundingDebits'].get('console.txt',{})
   assert set(debits)<= {'child_output'}
   if case!='console-normal':assert lease in after['inFlight']
   if case=='console-underfunded':
    assert after['phase']=='FAILURE_DRAIN'and result['stdout']['captureComplete']is False
    assert after['remaining']['guardian']==before['remaining']['guardian']
   value={'case':case,'pass':True,'childPID':process.pid,'payloadBytes':len(payload),'sha256':hashlib.sha256(payload).hexdigest(),'fundingDebits':debits,'leaseHeld':lease in after['inFlight'],'phase':after['phase'],'result':result}
  elif case.startswith('audit'):
   audit=AuditQueue(budget,'guardian',root/'guardian')
   payloads=[]
   if case=='audit-full-failure':
    # Exactly the original 64 permits, acquired and submitted before any writer.
    for i in range(64):
     audit.acquire(1);p=hashlib.sha256(str(i).encode()).digest()*32;payloads.append(p);audit.submit(1,p)
    assert audit.produced==64 and audit.permits==0
    budget.begin_failure_drain(RuntimeError('MOCK_ACQUIRED_64_ROWS_THEN_FAILURE'))
    audit.start();result=audit.close()
   else:
    audit.start()
    for i in range(16):
     audit.acquire(1);p=('audit-source-%03d'%i).encode();payloads.append(p);audit.submit(1,p)
    audit.barrier();result=audit.close()
   ref=budget.member_reference('health-audit.bin');data=read_reference(root/'guardian/normal-evidence.pack',ref,require_sealed=case=='audit-normal')
   at=0;decoded=[]
   while at<len(data):
    seq,kind,n=HEADER.unpack_from(data,at);at+=HEADER.size;decoded.append(data[at:at+n]);at+=n
   assert decoded==payloads and result['producedSeq']==result['committedSeq']==len(payloads)
   after=budget.snapshot();debits=after['memberFundingDebits']['health-audit.bin'];assert set(debits)=={'monitor'}
   assert after['remaining']['guardian']==before['remaining']['guardian']
   value={'case':case,'pass':True,'rows':len(payloads),'logicalBytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'fundingDebits':debits,'leaseHeld':audit.lease in after['inFlight'],'phase':after['phase']}
  elif case in('stage','stage-normal-drain'):
   from aeris_runtime.member_stage import MemberStage
   stage=budget._create_member_stage('admission.json');assert stage.maximum==8192 and stage.funding==12288
   try:stage.produce({'tooLarge':'x'*8192})
   except ValueError as error:assert str(error).startswith('STORAGE_PROFILE_')
   else:raise AssertionError('OLD_LOGICAL_CAP_NOT_ENFORCED')
   # Finish the explicitly failed serializer scope as the original wrapper does.
   with budget._locked():
    state=budget._state();state['memberStageActive']=None;budget._save(state)
   with budget.use_lease(stage.lease):
    budget.local.stage_finalize=stage.lease;budget.release_lease(stage.lease)
   budget._failure_producers.pop(id(stage));budget.local.stage_finalize=None
   # Terminal records require producer EOF; use real empty console and audit seals.
   lease=budget.reserve_lease({'child_output':500*1024+16384});process=subprocess.Popen([sys.executable,'-c','pass'],stdout=subprocess.PIPE,stderr=subprocess.STDOUT);budget.bind_lease_child(lease,process.pid)
   output=OwnedOutput(budget,'guardian',process,{'stdout':root/'guardian/console.txt'},maximum_each=500*1024,lease=lease);process.wait(timeout=5);output.close()
   audit=AuditQueue(budget,'guardian',root/'guardian');audit.start();audit.close()
   details=[b''.join(hashlib.sha256(('%d-%d'%(i,j)).encode()).digest()for j in range(40)).hex()[:2500]for i in range(16)]
   if case=='stage-normal-drain':
    # Explicit mock authorization fixture. Production normal-drain transition is not claimed.
    with budget._locked():
     state=budget._state();enrolled={str(v['childPID']):k for k,v in state['leaseActors'].items()if v.get('childPID')==os.getpid()and v.get('parentPID')==state['rootPID']}
     state['phase']='NORMAL_DRAIN';state['normalDrain']={'rootPID':state['rootPID'],'slot':root.name,'release':state['releaseEscrow']['release'],'sourceIdentity':state['sourceIdentity'],'enrolled':enrolled,'chargedBytesByOwner':{},'logicalBytesByOwner':{}};budget._save(state)
   publication=budget.write_member_value('closure.json',{'mockOnly':True,'details':details},closing=case=='stage-normal-drain')
   ref=budget.member_reference('closure.json');assert json.loads(read_reference(root/'guardian/normal-evidence.pack',ref,require_sealed=True))['details']==details
   after=budget.snapshot();assert set(after['memberFundingDebits']['closure.json'])=={'lifecycle'}
   value={'case':case,'pass':True,'admissionStageReservation':12288,'closureFunding':after['memberFundingDebits']['closure.json']}
  elif case=='foreign-after-eof':
   lease=budget.reserve_lease({'child_output':528384});process=subprocess.Popen([sys.executable,'-c','pass'],stdout=subprocess.PIPE,stderr=subprocess.STDOUT);budget.bind_lease_child(lease,process.pid)
   output=OwnedOutput(budget,'guardian',process,{'stdout':root/'guardian/console.txt'},maximum_each=500*1024,lease=lease);process.wait(timeout=5);output.thread.join(timeout=3)
   try:
    with budget.use_lease(lease):budget.write('guardian',root/'guardian/console.txt',b'not received from SDK',append=True)
   except ValueError as error:assert str(error)=='MEMBER_FUNDING_PARENT_SEAL_ONLY',str(error)
   else:raise AssertionError('FOREIGN_EOF_WRITE_ACCEPTED')
   assert budget.snapshot()['phase']=='FAILURE_DRAIN';value={'case':case,'pass':True,'leaseHeld':lease in budget.snapshot()['inFlight']}
  elif case=='foreign':
   fake=budget.reserve_lease({'child_output':528384})
   try:
    with budget.use_lease(fake):budget.write('guardian',root/'guardian/console.txt',b'foreign bytes',append=True)
   except ValueError as error:assert str(error)=='MEMBER_FUNDING_EXACT_SOURCE_REQUIRED',str(error)
   else:raise AssertionError('FOREIGN_PRODUCER_BILLED_CHILD_OUTPUT')
   assert budget.snapshot()['phase']=='FAILURE_DRAIN';value={'case':case,'pass':True,'leaseHeld':fake in budget.snapshot()['inFlight']}
  else:raise ValueError(case)
  assert conserved(before)==conserved(budget.snapshot()),'TOTAL_MONEY_CONSERVATION'
  value.update(conservationVerified=True,guardianPID=os.getpid(),durationNs=time.monotonic_ns()-start,mockOnly=True)
  print(json.dumps(value,sort_keys=True),flush=True)

if __name__=='__main__':
 if len(sys.argv)>1 and sys.argv[1]=='--worker':
  # Parent binds lease before worker touches the ledger.
  sys.stdin.buffer.read(1);worker(sys.argv[2],Path(sys.argv[3]));raise SystemExit
 case=sys.argv[1]
 with TemporaryDirectory(prefix='.as06-',dir=REPO)as tmp,ExitStack()as stack:
  root=Path(tmp)/'m5601';root.mkdir()
  stack.enter_context(selection())
  from aeris_runtime import metadata_budget as mb,metadata_campaign as mc
  stack.enter_context(patch.object(mb.MetadataBudget,'source_identity',lambda self:'1'*64));stack.enter_context(patch.object(mc,'metadata_root',lambda:root.parent/'release'))
  budget=mb.MetadataBudget(root/'metadata-budget',inventory=lambda:{'metadataBytes':0},mock=True);assert budget.admit()['admitted']
  from aeris_runtime.diagnostic_job import DiagnosticJob
  job=DiagnosticJob(budget,root/'diagnostics/guardian-process',spawn=lambda *a,**kw:subprocess.Popen(*a,stdin=subprocess.PIPE,**kw))
  job.start([sys.executable,str(Path(__file__).resolve()),'--worker',case,str(root)]);job.process.stdin.write(b'1');job.process.stdin.close()
  try:
   result=job.wait(time.monotonic_ns()+20_000_000_000)
   def captured(name):
    r=result['capture'][name]
    if 'normalPrefixRef'in r:
     p=r['normalPrefixRef'];raw=(root/p['path']).read_bytes()[:p['bytes']];assert hashlib.sha256(raw).hexdigest()==p['sha256']
     tail=r.get('emergencySuffixRef')
     if tail:
      suffix=(root/tail['path']).read_bytes();assert len(suffix)==tail['bytes']and hashlib.sha256(suffix).hexdigest()==tail['sha256'];raw+=suffix
     assert hashlib.sha256(raw).hexdigest()==r['logicalSHA256'];return raw
    return (root/'diagnostics/guardian-process'/name).read_bytes()
   data=captured('stdout');err=captured('stderr')
   out=AREA/'evidence'/case;out.mkdir(parents=True,exist_ok=True)
   (out/'worker.stdout').write_bytes(data);(out/'worker.stderr').write_bytes(err);(out/'parent-receipt.json').write_text(json.dumps(result,indent=2)+'\n')
   for name in ['guardian/normal-evidence.pack','metadata-budget/metadata-ledger.json']:
    path=root/name
    if path.exists():(out/path.name).write_bytes(path.read_bytes())
   if result['exit']!=0:raise RuntimeError(err.decode()or json.dumps(result))
   row=json.loads(data);row['rootPID']=os.getpid();row['parentReceiptNormal']=result.get('format')=='aeris-diagnostic-child-close'
   (out/'result.json').write_text(json.dumps(row,sort_keys=True,indent=2)+'\n')
   for name in ['guardian/normal-evidence.pack','metadata-budget/metadata-ledger.json']:
    path=root/name
    if path.exists():(out/path.name).write_bytes(path.read_bytes())
   print(json.dumps(row,sort_keys=True))
  finally:
   if job.process.poll()is None:job.process.kill();job.process.wait(timeout=5)
   if job.output is not None:job.output.thread.join(timeout=3)
