"""Execute the whole draft fresh module on real sealed owner/held protocol ABI.
No candidate publication: owner is R4, draft transport globals are separate.
"""
import ast,base64,hashlib,importlib.util,json,subprocess,sys,types,os
from pathlib import Path
from unittest.mock import patch
A=Path(__file__).resolve().parent;R=A.parents[1]
sys.path[:0]=[str(R/'planning/native-e2e02'),str(R)]
# Construct the real owner before importing any draft-role source.
sys.path.insert(0,str(R/'planning/native-e2e01r4'))
from sealed_selection import selection,HERE,PIN,BASE_PATH
with selection()as(_,_s):
 from aeris_runtime.product_runtime import WorkbenchRuntime
 owner=WorkbenchRuntime(HERE/'polygon-capsule.zip',PIN,evidence=R/'evidence/betarc01/m7001',planning=R/'planning/betarc01',spec=HERE/'emulator-spec.json',seconds=180)
 program="import sys,base64;sys.path.insert(0,'planning/native-e2e02');from selected import draft_sources;print(base64.b64encode(draft_sources()[1]['aeris_runtime/fresh_transport.py']).decode())"
 raw=base64.b64decode(subprocess.run([sys.executable,'-B','-c',program],cwd=R,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'},capture_output=True,check=True,text=True,timeout=30).stdout.strip());helperSHA=hashlib.sha256(raw).hexdigest()
 m=types.ModuleType('aeris_runtime.qa_draft_fresh_transport');m.__package__='aeris_runtime';m.__file__=str(R/'planning/native-e2e02/runtime/polygon-capsule.zip')+'!/aeris_runtime/fresh_transport.py'
 exec(compile(raw,m.__file__,'exec',dont_inherit=True),m.__dict__)
 apk=m.candidate_apk(owner);assert apk==HERE/PIN/'native.apk'
 protocol=m.protocol
 contract=protocol.Contract(candidate_sha=owner.digest,apk=apk,apk_sha=owner.manifest['native']['APK_SHA256'],certificate_sha='1'*64,source_sha=owner.manifest['native']['sourceSHA256'],profile_sha='2'*64,profile_proof_sha='3'*64,profile_name='aeris-beta-m1',code_uid=None,expected_boot='12345678-1234-1234-1234-123456789abc',attempt_nonce='4'*32,adb=owner.spec['ADB'])
 assert protocol._verify_apk(contract)[2]==156275
 t=m.GuardedTransport(owner,None);t.proofs['fresh-install-intent.json']={'name':'fresh-install-intent.json','sha256':'5'*64}
 with patch.object(t,'read_proof',return_value=b'{}')as read:
  for bad in (owner.candidate/'native.apk',owner.candidate.parent/owner.digest/'native.apk'):
   try:t._admit_mutation(protocol.install_args(bad))
   except ValueError as e:assert 'COMMAND_NOT_AUTHORIZED'in str(e)
   else:raise AssertionError('stale path accepted')
  assert t._admit_mutation(protocol.install_args(apk))=='install'and read.call_count==1
  try:t._admit_mutation(protocol.install_args(apk))
  except ValueError as e:assert 'NO_MUTATION_RETRY'in str(e)
  else:raise AssertionError('duplicate install accepted')
 # Inspect exact run_owned body instead of faking all live guards to reach it.
 tree=ast.parse(raw);run=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='run_owned')
 calls=[n for n in ast.walk(run)if isinstance(n,ast.Call)and isinstance(n.func,ast.Name)and n.func.id=='Contract'];assert len(calls)==1
 kw=next(k for k in calls[0].keywords if k.arg=='apk');assert ast.dump(kw.value)==ast.dump(ast.parse('candidate_apk(owner)',mode='eval').body)
 result={'status':'PASS_INTEGRATED_DRAFT_FRESH_MODULE_REAL_R4_OWNER_NO_ACTORS','draftFreshModuleSHA256':helperSHA,'realOwnerClass':str(type(owner)),'selectedOwner':'SEALED_R4','realProtocolAndAPKSHARead':True,'realDraftGuardedTransportInstallMatcher':True,'staleBASEAndWrongArchiveParentRefused':True,'duplicateInstallRefused':True,'runOwnedAPKExpression':'AST_EXACT_candidate_apk(owner)_LIVE_FUNCTION_NOT_EXECUTED','proofReadMocked':True,'newCandidateSealed':False,'actorsStarted':False,'guardChanged':False,'authorityGranted':False}
 (A/'integrated-helper-result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
