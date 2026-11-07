"""Actual fresh archive adapters + original-byte TAR/index under mock Android.

Synthetic registry and paired input bytes do not certify real signed HID input.
Existing cold-source cryptographic verifier remains a separate prerequisite.
"""
from pathlib import Path
from types import SimpleNamespace as NS
from contextlib import nullcontext
from unittest.mock import patch
import base64,copy,hashlib,io,json,os,struct,sys,tarfile,tempfile,unittest
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
sys.path[:0]=[str(ROOT/'planning/betaandroid01/runtime/source'),str(ROOT),str(ROOT/'planning/nativejournal17')]
from planning.betarc01.archive.common_rc01 import canonical,sha
from planning.nativejournal17.receiver17 import MAGIC
from aeris_runtime import fresh_storage
from planning.betasimrc02 import archive,archive_receiver,archive_index
AUTH='a'*64;CAND='c'*64;ZERO='0'*64

class Registry:
 def __init__(self,used=False,closed=True,pending=False):
  self.rows=[];self.head=ZERO;self.files={'files/workspace':b'unchanged workspace'};self.proofs={}
  self.emit('FRESH_INIT',[AUTH]);self.initial=self.head
  for i in range(2):
   g=f'{i+1:032x}';ticket=self.emit('GEN_BEGIN',[g]);self.emit('GEN_COMMIT',[ticket,g,str(len(MAGIC)),ZERO,'0',str(i+1)])
   raw=MAGIC;last=ZERO;records=0
   if used and i==0:
    for n,kind,payload in[(1,1,b'{"synthetic":true}'),(2,2,b'200')]:
     body=struct.pack('!QQB',n,100+n,kind)+bytes.fromhex(last)+payload;digest=sha(body)
     record=struct.pack('!I',len(body)+32)+body+bytes.fromhex(digest)
     ticket=self.emit('APPEND_BEGIN',[g,str(n),str(len(raw)),str(len(raw)+len(record)),sha(record),digest])
     self.emit('APPEND_COMMIT',[ticket,str(100+n),str(n%2)]);raw+=record;last=digest;records=n
   disposition='CLOSED_VERIFIED'if records else'UNUSED'
   if closed:self.emit('CLOSE',[g,str(records),str(len(raw)),last,disposition,sha(raw),ZERO])
   self.files['files/product-input01/'+g+'.aj02']=raw
   if records:self.proofs[g]={'generation':g,'bytes':len(raw),'sha256':sha(raw),'records':records,
    'head':last,'disposition':disposition,'proofSHA256':'e'*64,'sourceClosedStatusBound':True,
    'candidateSHA256':CAND,'authorityRestorable':False,'APKSHA256':'b'*64,'sourceSHA256':'d'*64}
  if pending:self.emit('GEN_BEGIN',['f'*32])
  self.sync()
 def emit(self,kind,fields):
  body='\t'.join([str(len(self.rows)+1),self.head,kind,base64.b64encode('\t'.join(fields).encode()).decode()]).encode()
  self.head=sha(body);self.rows.append(body+b'\t'+self.head.encode()+b'\n');return self.head
 def sync(self):self.files['files/product-input-registry17/highwater.aj17']=b'AERIS_JOURNAL_REGISTRY17_V1\n'+b''.join(self.rows)
 def apply(self,plan,report):
  nonce='f'*32;request=self.emit('REQUEST_RESERVE',[nonce,'APPLY','0']);p=sha(plan);fields=[p,str(len(report['originals']))]
  for row in report['originals']:fields +=[row['generation'],str(row['bytes']),row['sha256'],row['disposition'],row['proofSHA256']]
  ticket=self.emit('ARCHIVE_BEGIN',fields);base='files/product-input-archives17/'+p+'/'
  commit=('AERIS_JOURNAL17_COMMITTED\t'+p+'\t'+sha(canonical(report)+b'\n')+'\n').encode()
  self.files[base+'intent-0.record']=plan;self.files[base+'commit-0.record']=commit
  for row in report['originals']:
   g=row['generation'];self.files[base+g+'.aj02']=self.files.pop('files/product-input01/'+g+'.aj02')
  self.emit('ARCHIVE_COMMIT',[ticket,'product-input-archives17/'+p,'intent-0.record',p,str(len(plan)),'commit-0.record',sha(commit),str(len(commit))])
  name='product-input-lifecycle17/request-'+nonce+'.json';raw=b'{}';self.files['files/'+name]=raw
  self.emit('REQUEST_RECEIPT',[request,nonce,name,str(len(raw)),sha(raw)]);self.sync()
 def tar(self,path):
  with tarfile.open(path,'w',format=tarfile.GNU_FORMAT)as t:
   for name,raw in self.files.items():
    item=tarfile.TarInfo(name);item.size=len(raw);item.uid=item.gid=10000;item.mtime=0;t.addfile(item,io.BytesIO(raw))
  return {'path':str(path),'bytes':path.stat().st_size,'sha256':sha(path.read_bytes()),'captureReceiptRef':{'synthetic':True}}

class ArchiveFlow(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(prefix='codex-tmp-rc02-archive-20261107-',dir=ROOT/'evidence/betasimrc02');self.addCleanup(self.tmp.cleanup)
  self.root=Path(self.tmp.name);self.output={};self.admin=[];self.registry=Registry();self.checkpoint={'format':'aeris-fresh-release-storage-anchor',
   'version':1,'candidateSHA256':CAND,'APK_SHA256':'b'*64,'nativeSourceSHA256':'d'*64,'genesisAuthorizationSHA256':AUTH,
   'registryHead':self.registry.head,'archiveReceivers':[],'approvedSources':[],'authorityRestorable':False}
  self.budget=NS(operation=lambda *_:nullcontext(),tick=lambda *_:None,write=self.write_budget)
  self.owner=NS(root=self.root,repo=ROOT,candidate=ROOT/'evidence/nativejournal17/candidates'/CAND,digest=CAND,
   manifest={'native':{'package':'vn.rtr.aeris.betasim09','APK_SHA256':'b'*64,'sourceSHA256':'d'*64}},
   budget=self.budget,write=self.write)
  self.store=self.root/'sessions/mock-run/android-api';self.store.mkdir(parents=True)
  d=NS(root=self.store,budget=self.budget,observer=NS(process=None),command=lambda *_a,**_k:b'',
   _cold_absence=lambda *_a: {},_installed_sha=lambda *_a: ({},{}),
   _export_private=lambda *a,**k:self.registry.tar(Path(a[1])),
   export17=lambda *a,**k:self.registry.tar(self.root/'after.tar'),close_observer=lambda: {'mock':True})
  self.case={'device':d,'resources':NS(children=[]),'companion':None,'root':self.root,'context':{'run':'mock-run'}}
  self.row={'kind':'archive-unused','selectedCount':2,'run':'mock-run'}
 def write_budget(self,owner,path,raw,*_a,**_k):path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw);return {'sha256':sha(raw)}
 def write(self,name,value,**kw):self.output[name]=copy.deepcopy(value);self.write_budget('',self.root/'reports'/name,(json.dumps(value,sort_keys=True,separators=(',',':'))+'\n').encode())
 def bind(self,owner,checkpoint,additional):return checkpoint,self.registry.proofs
 def capture(self,budget,kind,argv,**kwargs):
  at=argv.index('--backup');proof=(self.root/'reports/native17-cold-backup-proof.json').read_bytes()
  raw,plan=archive_receiver.receive_bytes(self.owner,argv[at+1],proof,self.checkpoint,[],cold_replay=lambda *_:(self.owner.manifest,self.store))
  out={'format':'aeris-journal17-fresh-cold-receiver-result','version':1,'reportBase64':base64.b64encode(raw).decode(),
   'reportSHA256':sha(raw),'planBase64':base64.b64encode(plan).decode(),'planSHA256':sha(plan),
   'readOnly':True,'actorsStarted':False,'authorityRestorable':False}
  return {'stdout':canonical(out)+b'\n','stderr':b'','failure':None,'captureComplete':True,'exit':0,'pid':1}
 def admin_apply(self,owner,case,operation,**kw):
  self.admin.append(operation)
  if operation=='APPLY':self.registry.apply(case['receiver17']['plan'],case['receiver17']['value']);case['admin17']={'registryHead':self.registry.head}
 def run_flow(self,capture=None,admin=None):
  with patch('aeris_runtime.fresh_storage.anchor',return_value=self.checkpoint),patch('aeris_runtime.fresh_qualification.require_sdk_pair'),\
   patch('aeris_runtime.integrated_release.step',return_value=self.row),patch.object(archive,'bind_sources',side_effect=self.bind),\
   patch.object(archive_receiver,'bind_sources',side_effect=self.bind),patch.object(archive_index,'closed_sources',side_effect=lambda *_:self.registry.proofs),\
   patch('aeris_runtime.metadata_budget.capture_command',side_effect=capture or self.capture),patch.object(archive,'enrolled_admin',side_effect=admin or self.admin_apply):
   return archive.perform(self.owner,self.case,'mock-anchor','a'*64,None,[],deadline_ns=1)
 def test_original_unused_full_archive_preserves_bytes_and_checkpoint(self):
  q=self.run_flow();self.assertEqual(self.admin,['PREVIEW','APPLY']);self.assertEqual(q['after']['activeJournals'],0)
  self.assertEqual(q['after']['archivedJournals'],2);self.assertFalse(q['flightAcceptance']);self.assertIn('native-storage-anchor-rc02.json',self.output)
 def test_original_used_and_unused_requires_signed_source_provider(self):
  self.registry=Registry(used=True);self.checkpoint['registryHead']=self.registry.head
  q=self.run_flow();self.assertEqual(q['after']['counters']['committedRecords'],2)
  self.assertEqual(q['after']['usedOriginalProofCount'],1)
 def test_used_without_root_approved_proof_never_reaches_admin(self):
  self.registry=Registry(used=True);self.checkpoint['registryHead']=self.registry.head;self.registry.proofs={}
  with self.assertRaisesRegex(ValueError,'USED_CURRENT'):self.run_flow()
  self.assertFalse(self.admin)
 def test_original_open_refused_before_admin(self):
  self.registry=Registry(closed=False);self.checkpoint['registryHead']=self.registry.head
  with self.assertRaisesRegex(ValueError,'SELECTED_ORIGINAL_CLOSE'):self.run_flow()
  self.assertFalse(self.admin)
 def test_pending_generation_refused_before_admin(self):
  self.registry=Registry(pending=True);self.checkpoint['registryHead']=self.registry.head
  with self.assertRaisesRegex(ValueError,'INDEX_PENDING'):self.run_flow()
  self.assertFalse(self.admin)
 def test_wrong_head_refused(self):
  self.checkpoint['registryHead']='f'*64
  with self.assertRaisesRegex(ValueError,'EXTERNAL_HOST_HEAD'):self.run_flow()
 def test_foreign_receiver_sha_refused_before_admin(self):
  def capture(*a,**k):
   q=self.capture(*a,**k);v=json.loads(q['stdout']);v['reportSHA256']='0'*64;q['stdout']=canonical(v);return q
  with self.assertRaisesRegex(ValueError,'RECEIVER_ORIGINAL_SHA'):self.run_flow(capture=capture)
  self.assertFalse(self.admin)
 def test_substituted_plan_refused_even_with_valid_plan_sha(self):
  def capture(*a,**k):
   q=self.capture(*a,**k);v=json.loads(q['stdout']);b=base64.b64decode(v['planBase64']).replace(b'package\tvn.rtr',b'package\vbad');v['planBase64']=base64.b64encode(b).decode();v['planSHA256']=sha(b);q['stdout']=canonical(v);return q
  with self.assertRaisesRegex(ValueError,'EXACT_PLAN_REPORT'):self.run_flow(capture=capture)
  self.assertFalse(self.admin)
 def test_partial_receiver_refused(self):
  def capture(*a,**k):q=self.capture(*a,**k);q['captureComplete']=False;return q
  with self.assertRaisesRegex(ValueError,'COMPLETE_EXIT0'):self.run_flow(capture=capture)
  self.assertFalse(self.admin)
 def test_interruption_after_apply_no_checkpoint_or_retry(self):
  def admin(*a,**k):
   self.admin_apply(*a,**k)
   if a[2]=='APPLY':raise OSError('injected post-apply unknown')
  with self.assertRaises(OSError):self.run_flow(admin=admin)
  self.assertNotIn('native-storage-anchor-rc02.json',self.output)
  with self.assertRaisesRegex(ValueError,'EXPLICIT_ONCE'):self.run_flow()
  self.assertEqual(self.admin,['PREVIEW','APPLY'])
 def test_lost_private_file_after_archive_refuses_checkpoint(self):
  def admin(*a,**k):
   self.admin_apply(*a,**k)
   if a[2]=='APPLY':del self.registry.files['files/workspace']
  with self.assertRaisesRegex(ValueError,'PRIOR_PRIVATE'):self.run_flow(admin=admin)
  self.assertNotIn('native-storage-anchor-rc02.json',self.output)
 def test_wrong_selected_count_refused_before_admin(self):
  self.row['selectedCount']=1
  with self.assertRaisesRegex(ValueError,'EXTRA_OR_MISSING'):self.run_flow()
  self.assertFalse(self.admin)
 def test_disk_quota_refusal_never_reaches_admin(self):
  self.budget.operation=lambda *_:(_ for _ in()).throw(ValueError('injected quota reserve'))
  with self.assertRaisesRegex(ValueError,'quota reserve'):self.run_flow()
  self.assertFalse(self.admin)
 def test_wrong_candidate_cold_replay_rejected_by_actual_receiver(self):
  backup=self.registry.tar(self.root/'before.tar');proof=canonical({'backupSHA256':backup['sha256']})
  with patch('aeris_runtime.integrated_release.step',return_value=self.row),self.assertRaisesRegex(ValueError,'COLD_BACKUP_IDENTITY'):
   archive_receiver.receive_bytes(self.owner,backup['path'],proof,self.checkpoint,[],cold_replay=lambda *_:({'native':{}},self.store))
 def test_wrong_profile_store_rejected_by_actual_receiver(self):
  backup=self.registry.tar(self.root/'before.tar');proof=canonical({'backupSHA256':backup['sha256']})
  with patch('aeris_runtime.integrated_release.step',return_value=self.row),self.assertRaisesRegex(ValueError,'COLD_BACKUP_IDENTITY'):
   archive_receiver.receive_bytes(self.owner,backup['path'],proof,self.checkpoint,[],cold_replay=lambda *_:(self.owner.manifest,self.root/'foreign'))
 def test_complete_registry_requires_fresh_genesis_binding(self):
  backup=self.registry.tar(self.root/'before.tar');checkpoint={**self.checkpoint,'genesisAuthorizationSHA256':'9'*64}
  with patch.object(archive_index,'closed_sources',return_value={}),self.assertRaisesRegex(ValueError,'FRESH_GENESIS_AUTHORIZATION'):
   fresh_storage.replay(self.owner,backup,checkpoint)

class SourceBinding(unittest.TestCase):
 def test_root_dispatch_executes_exact_fresh_archive_role_and_profile(self):
  import importlib.util
  from aeris_runtime.integrated_release import config
  path=HERE/'runtime/root.py';spec=importlib.util.spec_from_file_location('archive_root_mock',path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
  driver=HERE/'runtime/archive.py';pins={str(p.relative_to(ROOT)):sha(p.read_bytes())for p in(path,driver)}
  selected=ROOT/'evidence/nativejournal17/candidates'/CAND;calls=[];old=list(sys.path)
  try:
   with patch.object(sys,'argv',[str(path),'--candidate',str(selected),'--candidate-sha',CAND,'--role','archive-auto-first',
    '--execute-authorization','held-proof','--execute-authorization-sha','b'*64,'--storage-anchor','held-anchor','--storage-anchor-sha','c'*64]),\
    patch('aeris_runtime.candidate.load',return_value={'productInputClosure':{}}),patch('aeris_runtime.entry.module_origin_receipt'),\
    patch('aeris_runtime.product_inputs.validate',return_value={'pins':pins}),patch('aeris_runtime.release_plan_h13.require_execution'),\
    patch('planning.betasimrc02.admission.assess',return_value={'diskWholeAdmitted':True,'artifactWholeAdmitted':True,'metadataSourceInventoryAdmitted':True}),\
    patch.object(module.runpy,'run_path',side_effect=lambda *_a,**_k:calls.append(list(sys.argv))):module.main()
  finally:sys.path[:]=old
  self.assertEqual(len(calls),1);argv=calls[0];self.assertEqual(argv[0],str(driver))
  row=next(x for x in config()['steps']if x['id']=='archive-auto-first')
  self.assertEqual(argv[argv.index('--campaign-slot')+1],row['slot']);self.assertEqual(argv[argv.index('--run')+1],row['run'])
  self.assertEqual(argv[argv.index('--spec')+1],str(ROOT/config()['profileSpec']))
 def test_final_native_original_proof_publishes_fresh_checkpoint(self):
  from aeris_runtime.fresh_qualification import archive_check
  proof={'sourceCandidateSHA256':CAND,'nativeTARSHA256':'f'*64,'pendingTransactions':0,'freshGenesisAuthorizationSHA256':AUTH,
   'activeJournals':2,'archivedJournals':0,'registryHead':'9'*64,'counters':{'reservedRecords':0,'committedRecords':0}}
  output={};writes=[];raw=json.dumps(proof).encode()
  budget=NS(tick=lambda *_:None,operation=lambda *_:nullcontext(),write=lambda *a,**k:writes.append(a))
  owner=NS(root=ROOT/'evidence/betarc01/g501',manifest={'native':{'APK_SHA256':'b'*64,'sourceSHA256':'d'*64}},digest=CAND,
   budget=budget,write=lambda n,v:output.update({n:v}))
  captured={'stdout':raw,'stderr':b'','failure':None,'captureComplete':True,'exit':0,'pid':1}
  with patch('aeris_runtime.fresh_qualification.anchor',return_value={'authorizationSHA256':AUTH,'registryHead':'8'*64}),\
   patch('aeris_runtime.metadata_budget.capture_command',return_value=captured):
   result=archive_check(owner,{}, {'path':'original.tar','sha256':'f'*64},'final-close',deadline_ns=1,selected_closed=['1'*32,'2'*32])
  q=output['native-storage-anchor-rc02.json'];self.assertEqual(q['registryHead'],result['registryHead'])
  self.assertEqual(q['approvedSources'],[]);self.assertEqual(q['archiveReceivers'],[])
  self.assertEqual(q['genesisAuthorizationSHA256'],AUTH);self.assertFalse(q['authorityRestorable'])
 def test_root_dispatch_uses_new_archive_driver_not_historical(self):
  raw=(HERE/'runtime/root.py').read_text();self.assertIn("'maintenance':P.with_name('archive.py')",raw)
  self.assertNotIn('archive_h6',raw)
 def test_fresh_adaptation_keeps_all_strict_used_semantics(self):
  import ast
  old=ast.parse((ROOT/'planning/betarc01/archive/archive_rc01.py').read_text());new=ast.parse((HERE/'archive_index.py').read_text())
  for name in('_used_original','group','num','hash64','gen32','_receivers'):
   a=next(n for n in old.body if isinstance(n,ast.FunctionDef)and n.name==name);b=next(n for n in new.body if isinstance(n,ast.FunctionDef)and n.name==name)
   self.assertEqual(ast.dump(a),ast.dump(b))
 def test_missing_source_refs_cannot_be_silently_granted(self):
  from aeris_runtime.integrated_release import config
  row=config()['steps'][4];owner=NS(root=ROOT/'evidence/betarc01'/row['slot'],digest=CAND,candidate=ROOT/'evidence/nativejournal17/candidates'/CAND,repo=ROOT,manifest={'native':{}})
  state={'active':{'slot':row['slot']},'history':[{'slot':config()['steps'][3]['slot']}]}
  with patch('aeris_runtime.metadata_campaign.Escrow.read',return_value=(state,None,0)),patch('planning.betarc01.archive.common_rc01.approved_capsule',side_effect=ValueError('original approval absent')):
   with self.assertRaisesRegex(ValueError,'approval absent'):archive_receiver.bind_sources(owner,{'approvedSources':[]},[{'sha256':'a'*64}])
 def test_wrong_candidate_approved_source_rejected(self):
  from aeris_runtime.integrated_release import config
  row=config()['steps'][4];owner=NS(root=ROOT/'evidence/betarc01'/row['slot'],digest=CAND,candidate=ROOT/'evidence/nativejournal17/candidates'/CAND,repo=ROOT,manifest={'native':{}})
  state={'active':{'slot':row['slot']},'history':[{'slot':config()['steps'][3]['slot']}]}
  request={'candidateSHA256':'f'*64,'candidatePath':str(owner.candidate),'caseRoot':str(ROOT/'evidence/betarc01/g501')}
  with patch('aeris_runtime.metadata_campaign.Escrow.read',return_value=(state,None,0)),patch('planning.betarc01.archive.common_rc01.approved_capsule',return_value=(request,{'descriptor':{'native':{}}},None,None)):
   with self.assertRaisesRegex(ValueError,'SAME_RELEASE_COMPLETED_SOURCE'):archive_receiver.bind_sources(owner,{'approvedSources':[]},[{'sha256':'a'*64}])

if __name__=='__main__':unittest.main()
