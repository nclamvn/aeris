"""Adversarial re-enrollment checks; no actor/writer authority."""
import copy,fcntl,json,os,subprocess,sys,tempfile
from pathlib import Path
from unittest.mock import patch
from selected import AREA,REPO,BASE_PATH,selection,launcher
from host_contract import rebind
checks=[]
with selection():
 from aeris_runtime.fence_component import observe_lock
 original=launcher.host_receipt();row=original['locks'][0];old=dict(row,dev=original['historicalDevice'])
 assert rebind(old,row,old['dev'],row['dev'])==row;checks.append('explicit_current_full_lock_identity_no_old_device_fabrication')
 for key in ('ino','mode','nlink','size','blocks','mtimeNs','ctimeNs','path','dev'):
  bad=dict(row);bad[key]=bad[key]+1 if type(bad[key])is int else bad[key]+'-wrong'
  try:rebind(old,bad,old['dev'],row['dev'])
  except ValueError:pass
  else:raise AssertionError('accepted changed '+key)
 checks.append('nine_original_lock_field_corruptions_rejected')
 for field in ('volumeUUID','bootUUID','device'):
  bad=copy.deepcopy(original);bad['host'][field]=0 if field=='device'else'wrong'
  import base64,zlib,hashlib
  raw=(json.dumps(bad,sort_keys=True,separators=(',',':'))+'\n').encode()
  with patch.object(launcher,'HOST_RECEIPT',base64.b85encode(zlib.compress(raw)).decode()),patch.object(launcher,'HOST_RECEIPT_SHA',hashlib.sha256(raw).hexdigest()):
   launcher.host_receipt.cache_clear()
   try:launcher.host_receipt()
   except ValueError as e:assert 'HOST_CURRENT_VOLUME_BOOT'in str(e)
   else:raise AssertionError('foreign '+field+'accepted')
  launcher.host_receipt.cache_clear()
 checks.append('wrong_volume_boot_and_device_rejected')
 with patch.object(launcher,'HOST_RECEIPT_SHA','0'*64):
  launcher.host_receipt.cache_clear()
  try:launcher.host_receipt()
  except ValueError as e:assert 'HOST_RECEIPT_SHA'in str(e)
  else:raise AssertionError('bad receipt accepted')
 launcher.host_receipt.cache_clear();checks.append('receipt_sha_corruption_rejected')
 name,compressed=next(iter(original['legacyCompressedCurrentObservations'].items()));path=REPO/name;s=path.stat();amount=launcher.current_charge(path,s);assert amount==compressed['currentAllForkBytes']and amount>=s.st_blocks*512
 bad=copy.deepcopy(original);bad['legacyCompressedCurrentObservations'][name]['currentIdentity'][1]+=1
 with patch.object(launcher,'host_receipt',return_value=bad):
  try:launcher.current_charge(path,s)
  except ValueError as e:assert 'HOST_COMPRESSED_CURRENT_IDENTITY'in str(e)
  else:raise AssertionError('changed compressed inode accepted')
 checks.append('actual_all_forks_and_wrong_inode_rejection')
 with tempfile.TemporaryDirectory(prefix='.host-contract-',dir=AREA)as tmp:
  alias=Path(tmp)/'alias';alias.symlink_to(path)
  try:launcher.read_regular(alias,2*2**20,immutable=True)
  except (ValueError,OSError):pass
  else:raise AssertionError('symlink accepted')
 checks.append('read_alias_rejected')
 fd=os.open(row['path'],os.O_RDWR|os.O_NOFOLLOW);fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
 try:
  code='import os,fcntl,sys\nf=os.open(sys.argv[1],os.O_RDWR|os.O_NOFOLLOW)\ntry:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)\nexcept BlockingIOError:raise SystemExit(0)\nraise SystemExit(9)'
  proc=subprocess.run([sys.executable,'-B','-c',code,row['path']],capture_output=True,timeout=5);assert proc.returncode==0
 finally:os.close(fd)
 checks.append('real_second_process_busy_lock_cannot_acquire')
 from aeris_runtime import candidate,product_inputs
 assert str(candidate.load.__code__.co_filename).startswith(str(BASE_PATH))and 'current_product_validate'not in candidate.load.__code__.co_names
 assert product_inputs.validate is launcher.current_product_validate and product_inputs is not launcher.HOST_INPUT_ORIGINAL
 assert 'current_artifact_union'not in launcher.HOST_INPUT_ORIGINAL.charged_artifacts.__code__.co_names and launcher.HOST_INPUT_ORIGINAL.validate is not launcher.current_product_validate;checks.append('frozen_module_globals_intact_scoped_projection_explicit')
 from aeris_runtime import launch_namespace as ln
 terminal=REPO/'evidence/betarc01/reports/hosthealth14-supervisor.terminal';prefix=terminal.with_suffix('');raw=terminal.read_bytes()
 assert ln._closed_before_current_boot(prefix,raw)
 from types import SimpleNamespace
 with patch.object(__import__('polygon_capsule'),'read_regular',return_value=(raw,SimpleNamespace(st_mtime_ns=10**30))):
  assert not ln._closed_before_current_boot(prefix,raw)
 try:ln._closed_before_current_boot(prefix,raw+b'corrupt')
 except ValueError:pass
 else:raise AssertionError('different original terminal accepted')
 checks.append('preboot_closed_actor_does_not_bind_reused_pid_future_and_corrupt_refused')
report={'status':'PASS_HOST_REENROLLMENT_MOCK_NO_ACTORS','checks':checks,'groups':len(checks),'runtimeAuthority':False,'guardChanges':{'time':False,'quota':False,'sourceBytes':False},'newHostBindingAuthorized':True};(AREA/'host-contract-mock.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
