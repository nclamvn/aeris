"""Real source publisher-path schema and receiver, simulated writer boundary."""
from pathlib import Path
from contextlib import ExitStack,redirect_stdout
from unittest.mock import patch
from io import StringIO
import hashlib,importlib.util,json,os,tempfile
A=Path(__file__).resolve().parent;R=A.parents[1];lock=json.loads((A/'release-lock-specfix.json').read_text());PIN=lock['candidateSHA256'];code=lock['supervisor']['sha256']
sp=importlib.util.spec_from_file_location('scoped_supervisor_test',R/lock['supervisor']['path']);sup=importlib.util.module_from_spec(sp);sp.loader.exec_module(sup)
from sealed_selection import selection
with selection()as(base,s):
 from aeris_runtime.control_publications import Context,authority_obligations,authorization_document,PREFIX
 from aeris_runtime.integrated_release import roles
 from polygon_capsule import canonical,sha
 pairs=tuple((r,v['slot'])for r,v in roles().items());ctx=Context('1'*64,PIN,'2'*64,'3'*64,pairs,'4'*64,'5'*64,'6'*64);paths=authority_obligations(ctx)
 assert PREFIX==lock['supervisor']['receiptPrefixFromSealedSource']=='native-e2e01r4'
 role='fresh-install';hostrow=next(o for o in paths if o.role==role and o.kind=='host');authrow=next(o for o in paths if o.role==role and o.kind=='authorization')
 rows=[]
 with tempfile.TemporaryDirectory(prefix='.receiver-',dir=A)as temp,ExitStack()as mocks:
  home=Path(temp);hp=home/hostrow.path;ap=home/authrow.path;hp.parent.mkdir(parents=True)
  host={'role':role,'candidateSHA256':PIN,'supervisorSHA256':code,'producer':sup.process_identity()}
  def publish(h):
   raw=canonical(h);hp.write_bytes(raw)
   auth=authorization_document(PIN,role,dict(pairs)[role],ctx.role_plan_sha,{'path':str(hp),'bytes':len(raw),'sha256':sha(raw)});araw=canonical(auth);ap.write_bytes(araw);return sha(raw),sha(araw)
  calls=[]
  def no_writer(*args,**kwargs):calls.append(kwargs);assert kwargs['writer_authorization']['path']==str(ap);return None
  mocks.enter_context(patch.object(sup,'REPO',home));mocks.enter_context(patch.object(sup.launcher,'run',no_writer))
  hashes=publish(host)
  with redirect_stdout(StringIO()):sup.receive(role,*hashes,code)
  assert len(calls)==1;rows.append({'case':'publisher_paths_consumed_by_actual_receiver','pass':True,'writerBoundaryMocked':True})
  for kind in('producer','candidate','host-sha'):
   changed=dict(host)
   if kind=='producer':changed['producer']={**host['producer'],'pid':1}
   if kind=='candidate':changed['candidateSHA256']='0'*64
   hashes=publish(changed)
   if kind=='host-sha':hashes=('0'*64,hashes[1])
   before=len(calls)
   try:sup.receive(role,*hashes,code)
   except ValueError as e:assert 'SUPERVISOR_PROCESS_AND_ORIGINALS'in str(e)
   else:raise AssertionError('FOREIGN_SOURCE_ACCEPTED')
   assert len(calls)==before;rows.append({'case':kind+'_refused_before_writer','pass':True})
 result={'status':'PASS_RECEIVER_TRANSACTION_MOCK_NO_AUTHORITY','scope':'PUBLISHER_SCHEMA_PATH_AND_RECEIVER_IDENTITY_SHA_BOUNDARY','cases':rows,'prefixFromSealedSource':PREFIX,'prefixFromPackageDirectory':False,'fullRegistryWriterTransaction':'NOT_CHECKED_WRITER_BOUNDARY_MOCKED','actorAuthorityGranted':False,'oldReceiptsTouched':False}
 (A/'receiver-transaction-mock.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print('receiver transaction mock PASS',len(rows))
