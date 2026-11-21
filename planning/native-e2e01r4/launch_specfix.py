"""Inspect the synchronized product; explicitly dispatch only the next role."""
import argparse,hashlib,json,shutil,subprocess,sys
from pathlib import Path
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1]

def inspect_product():
 manifest=json.loads((AREA/'product-manifest-specfix.json').read_text());lock=json.loads((AREA/'release-lock-specfix.json').read_text())
 for name,row in manifest['files'].items():
  p=REPO/name
  if not p.is_file()or p.is_symlink()or hashlib.sha256(p.read_bytes()).hexdigest()!=row['sha256']:raise ValueError('PRODUCT_EXACT_FILE_SHA:'+name)
 if manifest['hostCandidateSHA256']!=lock['candidateSHA256']or manifest['APK_SHA256']!=lock['native']['APK_SHA256']:raise ValueError('PRODUCT_APK_HOST_LOCK_BINDING')
 from sealed_selection import selection,BASE_PATH,HERE
 from zipfile import ZipFile
 from types import ModuleType
 with selection():
  from aeris_runtime.policy import case_budget
  from aeris_runtime.integrated_release import config,roles
  from aeris_runtime.metadata_campaign import Escrow
  from aeris_runtime.failed_owner import fence_contract
  from aeris_runtime.fence_component import SupervisorFence
  from launcher import current_artifact_union as allocated_artifact_union
  from aeris_runtime.launch_namespace import retained_campaigns
  contract=fence_contract();f=SupervisorFence.acquire(*(r['path']for r in contract['locks']),expected=contract['locks'])
  try:
   cfg=config();escrow_root=REPO/cfg['metadataRoot']
   if escrow_root.is_symlink():raise ValueError('CURRENT_ESCROW_ALIAS')
   if escrow_root.exists():state,head,count=Escrow(escrow_root,lock['candidateSHA256'],cfg).read()
   else:
    # A never-created campaign is not an empty persisted escrow. Do not mkdir
    # or manufacture a checkpoint during preparation/inspection.
    from aeris_runtime.polygon_admission import REGISTRY
    if (REPO/REGISTRY).exists()or any((REPO/'evidence/betarc01'/r['slot']).exists()for r in cfg['steps']):raise ValueError('PARTIAL_NEW_CAMPAIGN_REQUIRES_ORIGINAL_RECONCILIATION')
    state,head,count=None,None,0
   if state is not None and state['active']is not None:raise ValueError('CURRENT_ROLE_ACTIVE_OR_FAILED_NO_AUTO_RETRY')
   completed=0 if state is None else state['completed'];sequence=list(roles());next_role=sequence[completed]if completed<len(sequence)else None
   with ZipFile(HERE/'polygon-capsule.zip')as z:
    policy=ModuleType('sealed_native_disk_policy');exec(compile(z.read('policy.py'),'sealed-native-policy','exec'),vars(policy))
   disk=policy.disk_requirements(case_budget(maximum_seconds=180),case_budget(maximum_seconds=760),roles())
   artifact=allocated_artifact_union(BASE_PATH.parent)+sum(r['artifactBytes']for r in retained_campaigns())+((HERE/'polygon-capsule.zip').stat().st_blocks*512+__import__('launcher')._engine_bootstrap_charge()+__import__('launcher')._engine_spec_charge()+(HERE/lock['candidateSHA256']).stat().st_blocks*512)+5*2**20
   if artifact>42356736:raise ValueError('PRODUCT_CUMULATIVE_ARTIFACT_CAP')
  finally:f.close()
 free=shutil.disk_usage(REPO).free
 return {'status':'VERIFIED_PREPARATION_NOT_ACTOR_ADMISSION','candidateSHA256':lock['candidateSHA256'],'APK_SHA256':manifest['APK_SHA256'],'nativePackage':manifest['nativePackage'],'views':manifest['ui']['views'],'nextRole':next_role,'roles':lock['roles'],'completedEscrowRoles':completed,'artifactBytesIncludingReserve':artifact,'artifactCapBytes':42356736,'reserveBytes':5*2**20,'actualFreeBytes':free,'requiredStageFreeBytes':disk['stageRequiredBytes'],'diskPrecheckFits':free>=disk['stageRequiredBytes'],'fullAdmissionPerformed':False,'emulatorStartedByInspect':False,'allNativeScreensRuntimeAccepted':False,'automaticRetry':False,'additionalGateProofRequired':next_role=='polygon'}

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--inspect',action='store_true');p.add_argument('--execute-next',action='store_true');p.add_argument('--image');p.add_argument('--gate-proof',action='append',default=[]);a=p.parse_args()
 if a.inspect and a.execute_next:p.error('choose inspect or execute-next')
 if not a.execute_next and(a.image or a.gate_proof):p.error('execution arguments require execute-next')
 result=inspect_product();print(json.dumps(result,ensure_ascii=False,indent=2),flush=True)
 if not a.execute_next:return
 if not result['diskPrecheckFits']:raise SystemExit('DISK_PRECHECK_REFUSED_NO_ACTORS_OR_NEW_RECEIPTS')
 role=result['nextRole']
 if role is None:raise SystemExit('ALL_ESCROW_ROLES_CLOSED_REQUIRES_SEPARATE_PRODUCT_ACCEPTANCE')
 if result['additionalGateProofRequired']and(not a.image or not a.gate_proof):raise SystemExit('POLYGON_REQUIRES_EXACT_IMAGE_AND_ORIGINAL_NATIVE_GATE_PROOF')
 if role!='polygon'and(a.image or a.gate_proof):p.error('image/gate-proof only applies to polygon')
 if (AREA/(role+'-execute.json')).exists():raise SystemExit('ROLE_ALREADY_ATTEMPTED_PRESERVE_NO_RETRY')
 # These are the original source-owned preflight and actual supervisor, not a
 # replacement launcher. Each dispatched role repeats live admission itself.
 if not(AREA/'admission-specfix.stdout').exists():subprocess.run([sys.executable,'-B',str(AREA/'screen_specfix.py')],cwd=REPO,check=True)
 argv=[sys.executable,'-B',str(AREA/'run_specfix.py'),role]
 if a.image:argv+=['--image',a.image]
 for ref in a.gate_proof:argv+=['--gate-proof',ref]
 raise SystemExit(subprocess.run(argv,cwd=REPO).returncode)

if __name__=='__main__':main()
