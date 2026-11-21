"""Actual newly sealed ZIP consumers. No owner context, C0, registry or actors."""
import hashlib,importlib,json,sys,os,shutil,faulthandler
from pathlib import Path
from io import StringIO
from contextlib import redirect_stdout,ExitStack
from unittest.mock import patch
A=Path(__file__).resolve().parent;R=A.parents[1];sys.path[:0]=[str(R/'planning/native-console03'),str(R)]
from sealed_selection import selection,HERE,PIN,BASE_PATH
roles=('fresh-install','sdk-first','sdk-second','native-gate','unused-maintenance','polygon')
slots=('m7201','m7202','m7203','r995','m7204','r996')
profile=R/'.local/betaintegrated01/betasim-runtime-native-console03'
root=R/'evidence/betarc01';before_roots={str(p)for p in root.iterdir()};assert not profile.exists()
faulthandler.dump_traceback_later(180,exit=True)
report={'candidateSHA256':PIN,'actorsStarted':False,'C0Created':False,'slotsCreated':False,'registryPublished':False,'checks':[]}
with selection()as(base,source),ExitStack()as stack:
 from aeris_runtime.product_runtime import WorkbenchRuntime
 from aeris_runtime import fresh_transport as fresh
 from aeris_runtime.avd_gate import rehearse
 from aeris_runtime.integrated_release import roles as declared,config
 from aeris_runtime.runtime_zip import inspect_driver
 owner=WorkbenchRuntime(HERE/'polygon-capsule.zip',PIN,evidence=root/slots[0],planning=R/'planning/betarc01',spec=HERE/'emulator-spec.json',seconds=180)
 assert owner.candidate==BASE_PATH and owner.candidate_archive==HERE/'polygon-capsule.zip' and owner.guardian is None and owner.budget is None
 apk=fresh.candidate_apk(owner);assert apk==HERE/PIN/'native.apk'
 protocol=fresh.protocol
 c=protocol.Contract(candidate_sha=PIN,apk=apk,apk_sha=owner.manifest['native']['APK_SHA256'],certificate_sha='1'*64,source_sha=owner.manifest['native']['sourceSHA256'],profile_sha='2'*64,profile_proof_sha='3'*64,profile_name='aeris-beta-m1',code_uid=None,expected_boot='12345678-1234-1234-1234-123456789abc',attempt_nonce='4'*32,adb=owner.spec['ADB'])
 assert protocol._verify_apk(c)[2]==156275
 t=fresh.GuardedTransport(owner,None);t.proofs['fresh-install-intent.json']={'name':'fresh-install-intent.json','sha256':'5'*64}
 with patch.object(t,'read_proof',return_value=b'{}'):
  for bad in(owner.candidate/'native.apk',owner.candidate.parent/PIN/'native.apk'):
   try:t._admit_mutation(protocol.install_args(bad))
   except ValueError as e:assert 'COMMAND_NOT_AUTHORIZED'in str(e)
   else:raise AssertionError('stale path accepted')
  assert t._admit_mutation(protocol.install_args(apk))=='install'
  try:t._admit_mutation(protocol.install_args(apk))
  except ValueError as e:assert 'NO_MUTATION_RETRY'in str(e)
  else:raise AssertionError('duplicate accepted')
 report['checks'].append({'kind':'actual_sealed_WorkbenchRuntime_and_transport','APK_SHA256':hashlib.sha256(apk.read_bytes()).hexdigest(),'oldWrongPathRefused':True,'duplicateRefused':True,'proofReadBoundary':'MOCKED_ONLY_NO_DISPATCH','constructorShapeFields':'SYNTHETIC_CERT_BOOT_NONCE_PROFILE_NOT_DEVICE_QUALIFICATION'})
 assert owner.spec_path.stat().st_nlink==1 and owner.spec_raw==source['emulator-spec.json'];p=rehearse(owner)
 report['checks'].append({'kind':'actual_avd_gate_rehearse','result':p,'specNlink':owner.spec_path.stat().st_nlink,'newProfileAbsent':not profile.exists()})
 drivers={'forensic':'planning/betasimrc02/runtime-betasim25-repair02/fresh.py','sdk':'planning/betaandroid02/runtime/sdk.py','native':'planning/betaandroid02/runtime/native.py','maintenance':'planning/betasimrc02/runtime/archive.py','owner':'planning/betasimrc02/g3live/owner.py'}
 # A real source selection is required even for read-only driver CLI ingress.
 # Derive it exactly as admission_supervisor does, without creating a writer.
 from aeris_runtime import polygon_admission as scope
 from aeris_runtime.failed_owner import fence_contract
 from aeris_runtime.fence_component import SupervisorFence
 from aeris_runtime.admission_supervisor import read_predecessor
 from aeris_runtime.pipeline_contract import require_closed_contract
 from polygon_capsule import canonical
 from zipfile import ZipFile
 identities=fence_contract()['locks'];fence=SupervisorFence.acquire(*(r['path']for r in identities),expected=identities);stack.callback(fence.close)
 raw,head,pids=read_predecessor(BASE_PATH,base)
 with ZipFile(HERE/'polygon-capsule.zip')as z:seal=json.loads(z.read('manifest.json'))
 pins=scope.sha(canonical({**base['sourceSHA256'],**seal['resolved']}));sourceSHA=scope.sha(canonical({'candidate':PIN,'pins':pins}));lock=json.loads((HERE.parent/'release-lock.json').read_text());allocation=lock['artifact']['currentOwnBytes']+sum(r['artifactBytes']for r in lock['artifact']['retained'])+lock['artifact']['reserveBytes']
 selected=scope.Selection(PIN,sourceSHA,config()['profileSpec'],scope.sha(source['emulator-spec.json']),seal['resolved']['aeris_runtime/assets/release-plan-h13.json'],pins,seal['resolved']['aeris_runtime/admission_supervisor.py'],seal['resolved']['aeris_runtime/selected_history.py'],fence,os.getpid(),require_closed_contract()['sourcePinsSHA256'],allocation,str(HERE/'launcher.py'))
 stack.enter_context(scope.select(selected));assert scope._WRITER is None
 report['sourceSelection']='REAL_VERIFIED_ZIP_PINS_REAL_SIX_FENCES_NO_WRITER_PERMIT'
 declared_rows=declared();assert tuple(declared_rows)==roles
 for name,slot in zip(roles,slots):
  row=declared_rows[name];assert row['slot']==slot;kind=row['driver'];argv=[str(R/drivers[kind]),'--candidate',str(HERE/'polygon-capsule.zip'),'--candidate-sha',PIN,'--spec',str(HERE/'emulator-spec.json')]
  if kind=='sdk':argv+=['--role',name]
  if kind in('native','maintenance','owner'):argv+=['--node',shutil.which('node'),'--slot'if kind=='native'else'--campaign-slot',slot,'--run',row['run']]
  if kind in('maintenance','owner'):argv+=['--storage-anchor',str(root/slots[roles.index(name)-1]/'reports/native-storage-anchor-rc02.json'),'--storage-anchor-sha','0'*64]
  if kind=='owner':
   from aeris_runtime.release_plan_h13 import plan
   argv+=['--image','sha256:'+'0'*64,'--seconds',str(row['seconds']),'--remaining-generations',str(row['remainingGenerations']),'--scenario',str(R/plan()['sourceScenario'])]
  with redirect_stdout(StringIO())as captured:checked=inspect_driver(name,HERE/'polygon-capsule.zip',PIN,argv)
  emitted=json.loads(captured.getvalue());assert emitted['candidateSHA256']==PIN and emitted['slot']==slot and emitted['candidateZIP']==str(HERE/'polygon-capsule.zip')and emitted['artifactCandidateDirectory']==str(BASE_PATH)and not emitted['actorsStarted']and not emitted['slotCreated']
  report['checks'].append({'kind':'actual_inspect_driver_CLI','role':name,'receipt':checked,'stdout':emitted,'nondispatchInputs':'ZERO_DIGEST_STORAGE/IMAGE_NO_EXECUTION_QUALIFICATION'})
  (A/'sealed-consumers-progress.json').write_text(json.dumps(report,indent=2)+'\n')
 assert owner.budget is None and owner.guardian is None
assert before_roots=={str(p)for p in root.iterdir()}and not profile.exists()and all(not(root/s).exists()for s in slots)
report['status']='PASS_ACTUAL_SEALED_CONSUMERS_READONLY_NOT_ADMISSION'
(A/'sealed-consumers-result.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'status':report['status'],'checks':len(report['checks']),'candidateSHA256':PIN,'actorsStarted':False}))
