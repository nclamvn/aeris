"""Real sealed WorkbenchRuntime ABI; no context enter, ledger write or actors.
The helper under review is imported from a caller-supplied Python file. The owner,
ZIP loader, APK bytes, Contract, verifier and transport gate are production objects.
This is pre-package ABI evidence, not a successor sealed-source qualification.
"""
import argparse,hashlib,importlib.util,json,sys
from pathlib import Path
from unittest.mock import patch
A=Path(__file__).resolve().parent;R=A.parents[1]
p=argparse.ArgumentParser();p.add_argument('--helper',type=Path,default=R/'planning/native-e2e01/owner-contract-repair/candidate_assets.py');args=p.parse_args()
sys.path[:0]=[str(R/'planning/native-e2e01r4'),str(R)]
from sealed_selection import selection,HERE,PIN,BASE_PATH
spec=importlib.util.spec_from_file_location('candidate_apk_under_review',args.helper);helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
checks=[]
def rejected(fn,code):
 try:fn()
 except ValueError as e:assert code in str(e),str(e)
 else:raise AssertionError('expected reject '+code)
with selection()as(_,source):
 from aeris_runtime.product_runtime import WorkbenchRuntime
 from aeris_runtime import fresh_transport as fresh
 protocol=fresh.protocol
 evidence=R/'evidence/betarc01/m7001'
 before={str(p):hashlib.sha256(p.read_bytes()).hexdigest()for p in evidence.rglob('*')if p.is_file()}
 owner=WorkbenchRuntime(HERE/'polygon-capsule.zip',PIN,evidence=evidence,planning=R/'planning/betarc01',spec=HERE/'emulator-spec.json',seconds=180)
 assert type(owner)is WorkbenchRuntime and owner.candidate==BASE_PATH and owner.candidate_archive==HERE/'polygon-capsule.zip'and owner.budget is None and owner.guardian is None
 old=fresh.candidate_apk(owner);apk=helper.candidate_apk(owner)
 assert old!=apk and not old.exists()and apk==HERE/PIN/'native.apk'
 checks.append('sealed_R4_original_wrong_path_reproduced_on_real_owner')
 fields=dict(candidate_sha=owner.digest,apk=apk,apk_sha=owner.manifest['native']['APK_SHA256'],certificate_sha='1'*64,source_sha=owner.manifest['native']['sourceSHA256'],profile_sha='2'*64,profile_proof_sha='3'*64,profile_name='aeris-beta-m1',code_uid=None,expected_boot='12345678-1234-1234-1234-123456789abc',attempt_nonce='4'*32,adb=owner.spec['ADB'])
 contract=protocol.Contract(**fields);assert protocol._verify_apk(contract)[2]==156275
 checks.append('real_contract_and_real_immutable_APK_reader_accept_correct_path')
 rejected(lambda:protocol.Contract(**{**fields,'apk':owner.candidate/'native.apk'}),'FRESH_INSTALL_EXACT_CANDIDATE_APK_PATH')
 checks.append('real_contract_refuses_BASE_parent_digest_mismatch')
 with patch.object(fresh,'candidate_apk',helper.candidate_apk):
  transport=fresh.GuardedTransport(owner,None)
  transport.proofs['fresh-install-intent.json']={'name':'fresh-install-intent.json','sha256':'5'*64}
  with patch.object(transport,'read_proof',return_value=b'{}')as read:
   rejected(lambda:transport._admit_mutation(protocol.install_args(old)),'FRESH_OWNER_COMMAND_NOT_AUTHORIZED')
   assert transport._admit_mutation(protocol.install_args(apk))=='install';assert read.call_count==1
   rejected(lambda:transport._admit_mutation(protocol.install_args(apk)),'FRESH_OWNER_NO_MUTATION_RETRY')
 checks.append('real_GuardedTransport_install_gate_correct_path_once_only')
 assert owner.budget is None and owner.guardian is None
 assert before=={str(p):hashlib.sha256(p.read_bytes()).hexdigest()for p in evidence.rglob('*')if p.is_file()}
 result={'status':'PASS_REAL_OWNER_ABI_HELPER_REGRESSION_NO_ACTORS','checks':checks,'helperPath':str(args.helper),'helperSHA256':hashlib.sha256(args.helper.read_bytes()).hexdigest(),'realOwnerClass':str(type(owner)),'selectedSealedSource':'R4','helperInstalledIntoCandidate':False,'correctAPK':str(apk),'oldEvidenceChanged':False,'guardChanged':False,'mockedBoundary':'GuardedTransport.read_proof only, no execute/_capture/run_owned','syntheticShapeFields':['certificate_sha','profile_sha','profile_proof_sha','expected_boot','attempt_nonce'],'successorQualification':'REQUIRED_AFTER_PACKAGE: exact sealed sources + all six inspect_driver + rehearse + namespace + actual admission','Android':'NOT_RUN','SITL':'NOT_RUN'}
 (A/'real-owner-result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
