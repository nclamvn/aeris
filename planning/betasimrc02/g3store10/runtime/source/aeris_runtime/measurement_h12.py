"""H11 evolved native continuation. No install, old APPLY, automatic archive or rights restore."""
from pathlib import Path
from .member_pack import logical_original
import hashlib,json,re,time
from .paths import PACKAGE_ROOT,repository
from .metadata_budget import encoded
from .native17 import need,sha,decode,workspace17,PACKAGE
from .once_reader import read_ref,read_receipts
from .status15_reader import command
from .installclosure_h4 import original_command,safe_code_path,package_state,STAT,COLD,PRIVATE
from .reconcile_h7 import originals,rich_table
from planning.betarc01.continuation_h11.anchor import reconcile,source_replay,verify_progress

def prior_originals():
 """Last verified m902 boot is not an invented G106 boot or current state."""
 from types import SimpleNamespace
 from .reconcile_h11 import verify_sdk
 repo=repository();asset=decode((PACKAGE_ROOT/'assets/health-h12-prior-originals.json').read_bytes())
 need(asset.get('format')=='aeris-h12-prior-source-originals'and asset.get('version')==1 and asset.get('lastVerifiedSlot')=='m902'and asset.get('failedPreActivitySlot')=='g106'and asset.get('failedKernelBootUUIDCaptured')is False,'H12_PRIOR_ASSET')
 for name,ref in asset['files'].items():
  p=repo/name;allowed=p.is_relative_to(repo/'evidence/betarc01')or p==repo/'evidence/nativejournal17/candidates'/asset['priorCandidateSHA256']/'candidate.json';need(allowed and not any(q.is_symlink()for q in[p,*p.parents])and p.is_file()and p.stat().st_size==ref['bytes']and sha(p.read_bytes())==ref['sha256'],'H12_PINNED_PRIOR_ORIGINAL:'+name)
 digest=asset['priorCandidateSHA256'];candidate=repo/'evidence/nativejournal17/candidates'/digest
 manifest=decode((candidate/'candidate.json').read_bytes());need(sha(encoded(manifest).rstrip(b'\n'))==digest,'H12_PRIOR_CANDIDATE_BYTES')
 reportpath=repo/'evidence/betarc01/m902/reports/coldboot-h11.json';report=decode(reportpath.read_bytes());store=reportpath.parents[1]/'sessions/beta-rc01-sdk-reconcile02/android-api'
 row,boot,_=original_command(store,report['samples'][-1]['commandRefs']['boot'],['cat','/proc/sys/kernel/random/boot_id']);adb=decode(read_ref(store,row['argvRef']))[0]
 owner=SimpleNamespace(repo=repo,root=repo/'evidence/betarc01/m902',digest=digest,manifest=manifest,case={'device':SimpleNamespace(root=store,adb=adb)})
 semantic=verify_sdk(owner,{'sdkOnlyH11':report})
 need(report['rootPrivateBackup']['sha256']==source_replay()['asset']['raw']['sha256'],'H12_PRIOR_EXACT_ANCHOR_TAR')
 for slot,normal in(('m902',True),('g106',False)):
  base=repo/'evidence/betarc01'/slot;guardian=decode(logical_original(base/'guardian/closure.json'));proc=decode((base/'diagnostics/guardian-process/close.json').read_bytes());terminal=decode((base/'reports/owner-terminal.json').read_bytes())
  need(guardian.get('APStarted')is False and guardian.get('flightAcceptance')is False and proc.get('pid',0)>0 and guardian.get('outputCapture')and all(v.get('captureComplete')is True and v.get('failure')is None for v in guardian['outputCapture'].values())and all(v.get('captureComplete')is True and v.get('failure')is None for v in proc['capture'].values()),'H12_PRIOR_PHYSICAL_OUTPUT_CLOSED')
  if normal:
   need(type(guardian.get('exit'))is int and guardian['exit']==0 and guardian.get('failure')is None and guardian.get('exceptionalPhysicalDisposal')is False and guardian.get('cleanupNotes')==[]and guardian.get('durablyDrained')is True and type(proc.get('exit'))is int and proc['exit']==0 and terminal.get('status')=='SDK_ONLY_POSITIVE_CLOSED_AWAITING_ROOT_COLD_ACCEPTANCE','H12_LAST_VERIFIED_NORMAL_M902')
  else:
   need(guardian.get('exceptionalPhysicalDisposal')is True and type(guardian.get('exit'))is int and guardian['exit']==0 and guardian.get('failure')=='RuntimeError:SIMULATOR_FAILED_PHYSICAL_DISPOSAL_NOT_ACCEPTANCE'and type(proc.get('exit'))is int and proc['exit']!=0 and terminal.get('candidateSHA256')==digest and terminal.get('status')=='FAILED_PHYSICAL_DISPOSAL_RECORDED_NOT_ACCEPTANCE'and terminal.get('APStarted')is False and terminal.get('normalCompletedClosureClaimed')is False and terminal.get('secondaryErrors')==[]and all(x.get('returned')is True for x in terminal['cleanupSteps']),'H12_G106_FAILED_NOT_NORMAL')
   failedstore=base/'sessions/beta-rc01-native01/android-api';commands=read_receipts(failedstore,'command');need(len(commands)==2 and commands[-1].get('failure')=='TimeoutError:timed out','H12_FAILED_PRE_ACTIVITY_TWO_ORIGINAL_COMMANDS')
   need(not read_receipts(failedstore,'request'),'H12_NO_ACTIVITY_REQUEST_OR_ADMIN')
 return {'lastVerifiedSlot':'m902','lastVerifiedCandidateSHA256':digest,'lastVerifiedReportSHA256':sha(reportpath.read_bytes()),'lastVerifiedKernelBootUUID':boot.decode().strip(),'failedSlot':'g106','failedKernelBootUUIDCaptured':False,'baseAPK':report['baseAPK'],'priorReconciliation':semantic,'priorAsset':asset}

def require_prior(proof,manifest,candidate):
 prior=prior_originals();anchor=source_replay()['asset'];need(manifest['native']['APK_SHA256']==anchor['APKSHA256']and manifest['native']['sourceSHA256']==anchor['nativeSourceSHA256'],'H12_UNCHANGED_NATIVE_BEFORE_ACTORS')
 expected={'format':'aeris-h12-root-measurement-prerequisite','version':1,'status':'ROOT_LAST_VERIFIED_M902_PLUS_FAILED_G106_CLOSED_NO_G106_BOOT_CLAIM','candidateSHA256':candidate,'selectedAPKSHA256':manifest['native']['APK_SHA256'],'authorityRestorable':False,'lastVerifiedSlot':prior['lastVerifiedSlot'],'lastVerifiedCandidateSHA256':prior['lastVerifiedCandidateSHA256'],'lastVerifiedReportSHA256':prior['lastVerifiedReportSHA256'],'lastVerifiedKernelBootUUID':prior['lastVerifiedKernelBootUUID'],'failedSlot':'g106','failedKernelBootUUIDCaptured':False}
 need(type(proof)is dict and all(proof.get(k)==v and type(proof[k])is type(v)for k,v in expected.items())and set(proof)==set(expected),'H12_EXACT_ROOT_MEASUREMENT_PREREQUISITE')
 return prior
def verify_measurement(owner,proof):
 c=owner.case;r=c['device'].root;need(type(proof)is dict and set(proof)=={'statusOnlyH12'},'H11_SDK_EXACT_PROOF');v=proof.get('statusOnlyH12');need(type(v)is dict and v.get('format')=='aeris-h12-status-only-observation'and type(v.get('version'))is int and v['version']==1 and v.get('status')=='SDK_ONLY_ORIGINALS_OBSERVED_AWAITING_NORMAL_CLOSE'and all(v.get(k)is False for k in('APKInstalled','ActivityStarted','APStarted','authorityRestorable','flightAcceptance'))and not any(k in v for k in('disposition','SDKQualificationClaimed','registrySemanticsChecked'))and owner.root.name=='m1001'and v.get('candidateSHA256')==owner.digest,'SDK_ONLY_EXACT_CURRENT_SOURCE')
 prior=prior_originals();need(v.get('priorKernelBootUUID')==prior['lastVerifiedKernelBootUUID']and v.get('priorBootScope')=='LAST_VERIFIED_M902_NOT_G106'and v.get('failedG106BootCaptured')is False,'H12_ACTUAL_PRIOR_BOOT_SCOPE');prep=json.loads(read_ref(r,v['preparationRef']));need(prep in read_receipts(r,'diagnostic')and prep.get('actualUID0')is True and prep.get('confirmation')=='READONLY_UID0_AND_SAME_KERNEL_BOOT_OBSERVED','SDK_ONLY_ORIGINAL_ROOT_PREPARATION');path=safe_code_path(v['baseAPK']);samples=v['samples'];need(type(samples)is list and len(samples)==2 and[s['offsetSeconds']for s in samples]==[0,30],'SDK_ONLY_FIXED_SAMPLES');boots=[];need(samples[1]['targetHostNs']-samples[0]['targetHostNs']==30_000_000_000,'SDK_ONLY_ORIGINAL_FIXED_TARGETS')
 for s in samples:
  refs=s['commandRefs'];need(original_command(r,refs['boot'],['cat','/proc/sys/kernel/random/boot_id'])[0]['startedHostNs']>=s['targetHostNs'],'SDK_ONLY_SAMPLE_NOT_BEFORE_TARGET')
  def cmd(k,args):return original_command(r,refs[k],args)[1]
  boot=cmd('boot',['cat','/proc/sys/kernel/random/boot_id']).decode().strip();need(re.fullmatch('[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}',boot)is not None,'SDK_ONLY_ACTUAL_BOOT');boots.append(boot)
  need(cmd('user',['am','get-current-user'])==b'0\n'and cmd('cold',['sh','-c',COLD])==b'ABSENT\n','SDK_ONLY_USER_AND_COLD');need(cmd('path',['pm','path',PACKAGE]).decode().strip()=='package:'+path,'SDK_ONLY_PM_PATH');need(cmd('sha',['sha256sum',path]).decode().split()==[owner.manifest['native']['APK_SHA256'],path],'SDK_ONLY_SELECTED_SHA');need(package_state(cmd('dump',['dumpsys','package',PACKAGE]),broken=False)==v['baseAPK'],'SDK_ONLY_PARSED_PM_UID')
 need(prep['kernelBootUUID']==boots[0]and boots[0]==boots[1]and boots[0]!=v['priorKernelBootUUID'],'SDK_ONLY_FRESH_STABLE_BOOT')
 need(original_command(r,v['finalUIDRef'],['id','-u'])[1]==b'0\n'and original_command(r,v['finalStatRef'],['sh','-c',STAT])[1].startswith(b'directory 10141 10141 ')and original_command(r,v['finalColdRef'],['sh','-c',COLD])[1]==b'ABSENT\n','SDK_ONLY_ACTUAL_ROOT_PRIVATE_COLD')
 backup=v['rootPrivateBackup'];p=Path(backup['path']);need(p==r.parent/'native-restart-metadata.tar'and p.is_file()and not p.is_symlink()and hashlib.sha256(p.read_bytes()).hexdigest()==backup['sha256'],'SDK_ONLY_EXACT_CURRENT_BACKUP');cap=json.loads(read_ref(r,backup['captureReceiptRef']));need(cap in read_receipts(r,'diagnostic')and cap.get('captureComplete')is True and cap.get('failure')is None and type(cap.get('exit'))is int and cap['exit']==0 and cap.get('bytesRetained')==p.stat().st_size and cap.get('path')==str(p)and cap.get('fullOriginalFiles')is True and read_ref(r,cap['stderrRef'])==b'','SDK_ONLY_ORIGINAL_TAR_CAPTURE');argv=json.loads(read_ref(r,cap['argvRef']));need(argv==[c['device'].adb,'-s','emulator-5582','exec-out','tar','-C',PRIVATE,'-cf','-','files'],'SDK_ONLY_FIXED_ROOT_TAR');row,cold,_=original_command(r,v['afterBackupColdRef'],['sh','-c',COLD]);need(cold==b'ABSENT\n'and row['startedHostNs']>=cap['finishedHostNs'],'SDK_ONLY_COLD_AFTER_TAR');need(backup['sha256']==source_replay()['asset']['raw']['sha256'],'H12_EXACT_ORIGINAL_M801_TAR_BYTES');semantic=reconcile(p,backup['sha256'],source_candidate=owner.digest,native_apk_sha=owner.manifest['native']['APK_SHA256'],native_source_sha=owner.manifest['native']['sourceSHA256']);observed=v.get('tarProfileObservation');need(type(observed)is dict and observed.get('observation')==semantic['tarTransportProfile']and observed.get('originalCaptureRef')==backup['captureReceiptRef'],'H11_EXPLICIT_PROFILE_OBSERVATION_AND_ORIGINAL_CAPTURE')
 if owner.root.name=='m1001':
  prior=decode((owner.repo/'evidence/betarc01/m902/reports/coldboot-h11.json').read_bytes());need(rich_table(p)==rich_table(prior['rootPrivateBackup']['path']),'H11_SECOND_BOOT_WHOLE_PRIVATE_UNCHANGED')
 return {'originalPrivateBytesConserved':True,'pendingTransactions':semantic['pendingTransactions'],'reconciliation':semantic,'actualKernelBootUUID':boots[0],'flightAcceptance':False}
